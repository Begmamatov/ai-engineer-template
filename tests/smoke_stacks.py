"""Real builds in disposable projects. Requires Maven Central, npm and Chrome."""
import subprocess
from test_engine import Base


class BuildProfiles(Base):
    def build(self, kind, stack, files, settings={}):
        self.project(kind, stack, approved=False)
        self.put('specs/001/files.txt', '\n'.join(files))
        self.call('plan')
        for name, body in settings.items():
            self.put(name, body)
        if stack in ('react', 'next'):
            subprocess.run(['npm', 'install', '--no-audit', '--no-fund'], cwd=self.root, check=True)
        self.approve('base')
        self.approve('001')
        self.call('ready')
        for name, body in files.items():
            self.put(name, body)
        self.assertIn('ci code', self.call('ci'))

    def test_spring(self):
        self.build('api', 'spring', {
            'src/main/java/example/App.java': '''package example;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
@SpringBootApplication
@RestController
public class App {
    public static void main(String[] args) { SpringApplication.run(App.class, args); }
    @GetMapping("/hello") public String hello() { return "hello"; }
}''',
            'src/test/java/example/AppTest.java': '''package example;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.beans.factory.annotation.Autowired;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
@SpringBootTest
class AppTest {
    @Autowired App app;
    @Test void greeting() { assertEquals("hello", app.hello()); }
}'''})
        self.assertTrue(any((self.root/'target').glob('*.jar')))
        # Even an approved Maven setting cannot switch the tests off.
        for setting, ok in (('-DskipTests', True), ('-Dtest=AppTest', False)):
            with self.subTest(setting):
                self.put('.mvn/maven.config', setting)
                self.approve('base')
                self.assertIn('ci code' if ok else 'JAVA-01', self.call('ci', ok=ok))

    def test_react(self):
        self.build('web', 'react', {
            'src/main.tsx': """import {createRoot} from 'react-dom/client';
import {App} from './components/App';
createRoot(document.getElementById('root')!).render(<App />);""",
            'src/components/App.tsx': 'export function App() { return <h1>Hello</h1> }',
            'checks/App.test.tsx': """import {expect, test} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {App} from '../src/components/App';
test('renders heading', () => expect(renderToStaticMarkup(<App />)).toBe('<h1>Hello</h1>'));"""},
            {'vite.config.ts': "import {defineConfig} from 'vite';\nexport default defineConfig({build: {sourcemap: true}});\n"})
        self.assertTrue((self.root/'dist/index.html').exists())
        self.assertTrue(any((self.root/'dist/assets').glob('*.map')))  # vite.config.ts was used

    def test_next(self):
        page = """import Link from 'next/link';
import {Counter} from '../components/Counter';
export default function Home() {
  return <main><h1>Orders</h1><Counter /><Link href="/orders/42">Order 42</Link></main>;
}
"""
        order = """export default async function Order({params}: PageProps<'/orders/[id]'>) {
  const {id} = await params;
  return <h1>Order {id}</h1>;
}
"""
        spec = """import {expect, test} from '@playwright/test';
test('counts in the browser and opens an order', async ({page}) => {
  await page.goto('/');
  await page.getByRole('button', {name: 'Clicked 0'}).click();
  await expect(page.getByRole('button', {name: 'Clicked 1'})).toBeVisible();
  await page.getByRole('link', {name: 'Order 42'}).click();
  await expect(page.getByRole('heading', {name: 'Order 42'})).toBeVisible();
});
"""
        files = {
            'src/app/layout.tsx': """import type {ReactNode} from 'react';
export const metadata = {title: 'Orders'};
export default function Layout({children}: {children: ReactNode}) {
  return <html lang="en"><body>{children}</body></html>;
}
""",
            'src/app/page.tsx': page,
            'src/app/orders/[id]/page.tsx': order,
            'src/components/Counter.tsx': """'use client';
import {useState} from 'react';
export function Counter() {
  const [count, setCount] = useState(0);
  return <button onClick={() => setCount(count + 1)}>Clicked {count}</button>;
}
""",
            'checks/home.spec.ts': spec}
        self.build('web', 'next', files)
        self.assertTrue((self.root/'.next/BUILD_ID').exists())
        self.call('ready')  # the build must not rewrite an approved file
        self.call('ci')  # nor leave files that a second run rejects
        for path, body, reason in [
            ('src/app/page.tsx', page + 'const total: number = "1";\nexport const x = total;\n', "'typecheck'"),
            ('src/app/page.tsx', page.replace('<Counter />', '<a href="/">Home</a>'), "'lint'"),
            ('src/app/page.tsx', page + "import 'node:nothing';\n", "'build'"),
            ('checks/home.spec.ts', spec.replace("name: 'Clicked 1'", "name: 'Clicked 2'"), "'test'")]:
            with self.subTest(reason):
                self.put(path, body)
                self.stop(reason, 'ci')
                self.put(path, files[path])
        self.call('ci')
