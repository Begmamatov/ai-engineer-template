"""Build a disposable monorepo and load its React page in Chrome."""
import os
import secrets
import subprocess
from unittest import mock
from test_engine import Fullstack


class LiveStack(Fullstack):
    def test_database_to_browser(self):
        self.install = lambda: subprocess.run(
            ['npm', '--prefix', 'frontend', 'install', '--no-audit', '--no-fund'], cwd=self.root, check=True)
        self.setup_stack()
        env = dict(DB_PASSWORD=secrets.token_hex(24), COMPOSE_PROJECT_NAME='smoke' + secrets.token_hex(5),
                   WEB_PORT='18081')
        def run(*args):
            subprocess.run(args, cwd=self.root, check=True, timeout=300)

        with mock.patch.dict(os.environ, env):
            self.assertIn('ci code', self.call('ci'))
            run('npm','install','--no-save','--prefix','browser','playwright-core@1')
            try:
                run('docker','compose','up','-d')
                run('curl','--retry','30','--retry-delay','2','--retry-all-errors','-fsS',
                    'http://127.0.0.1:18081/api/status')
                sql = "SELECT count(*) FROM flyway_schema_history WHERE version='1' AND success"
                count = subprocess.check_output(['docker','compose','exec','-T','db','psql','-U','app',
                    '-d','app','-Atc',sql], cwd=self.root, text=True)
                self.assertEqual(count.strip(), '1')
                run('node','-e',"""const {chromium}=require('./browser/node_modules/playwright-core');
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage();
    await page.goto('http://127.0.0.1:18081');
    await page.getByText('Database: app',{exact:true}).waitFor({timeout:15000});
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})""")
            finally:
                run('docker','compose','down','--volumes')
