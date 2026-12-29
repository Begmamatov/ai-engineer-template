"""Real builds in disposable projects. Requires Maven Central and npm."""
import subprocess
from test_engine import Base


class BuildProfiles(Base):
    def build(self, kind, stack, files):
        self.project(kind, stack, approved=False)
        self.put('specs/001/files.txt', '\n'.join(files))
        self.call('plan')
        self.approve('base')
        self.approve('001')
        self.call('ready')
        for name, body in files.items():
            self.put(name, body)
        if stack == 'react':
            subprocess.run(['npm', 'install', '--no-audit', '--no-fund'], cwd=self.root, check=True)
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

    def test_react(self):
        self.build('web', 'react', {
            'src/main.tsx': """import {createRoot} from 'react-dom/client';
import {App} from './components/App';
createRoot(document.getElementById('root')!).render(<App />);""",
            'src/components/App.tsx': 'export function App() { return <h1>Hello</h1> }',
            'checks/App.test.tsx': """import {expect, test} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {App} from '../src/components/App';
test('renders heading', () => expect(renderToStaticMarkup(<App />)).toBe('<h1>Hello</h1>'));"""})
        self.assertTrue((self.root/'dist/index.html').exists())
