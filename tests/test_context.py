import json
from test_engine import Base


class Sessions(Base):
    def test_handoff_and_drift(self):
        self.python_api()
        self.call('handoff','001','--done','Added total','--next','Cover refunds','--evidence','unit tests OK')
        self.assertIn('Cover refunds',self.call('context','001','bug'))
        self.put('src/domain/core.py','value = 2')
        output = self.call('context','001','review')
        self.assertIn('STALE',output)
        self.assertNotIn('Cover refunds',output)
        self.call('handoff','001','--done','Updated total','--next','Review totals','--evidence','Not tested')
        self.assertIn('Review totals',self.call('context','001','review'))
        self.assertEqual(len(list((self.root/'knowledge/handoffs/001/all').glob('*.json'))),2)

    def test_scope(self):
        self.call('init','Shop','fullstack','fullstack')
        self.put('specs/002/spec.md','unrelated issue')
        self.put('.env','PRIVATE_EXAMPLE=never-read')
        output = self.call('context','001','bug','--area','frontend')
        self.assertIn('react-check',output)
        self.assertNotIn('spring-check',output)
        self.assertNotIn('backend/src',output)
        self.assertNotIn('unrelated issue',output)
        self.assertNotIn('never-read',output)
        self.assertIn('missing',output)
        self.assertIn('STOP',self.call('context','../001','bug',ok=False))

    def test_budget(self):
        self.project()
        self.put('docs/vision.md','X'*50000)
        output = self.call('context','001','plan','--budget','1500')
        self.assertLessEqual(len(output.encode()),1500)
        self.assertIn('omitted',output)
        self.assertIn('stale',output)
        self.assertIn('STOP',self.call('context','001','plan','--budget','10',ok=False))

    def test_note(self):
        self.project()
        args = ['remember','rule','refund','--source','docs/vision.md','--text','Refund only once']
        self.call(*args)
        self.assertIn('Refund only once',self.call('context','001','plan'))
        self.assertIn('exists',self.call(*args,ok=False))
        self.put('docs/vision.md','Changed')
        self.assertNotIn('Refund only once',self.call('context','001','plan'))
        self.assertIn('STALE',self.call('knowledge'))
        self.assertIn('STOP',self.call('remember','rule','bad','--source','.env','--text','x',ok=False))

    def test_links(self):
        self.project()
        f=self.root/'docs/vision.md'
        f.unlink()
        f.symlink_to(self.root/'AGENTS.md')
        self.assertIn('STOP',self.call('context','001','plan',ok=False))

    def test_conflicting_decision(self):
        self.project()
        p=self.root/'docs/decisions/001-stack.md'
        p.write_text(p.read_text()+' [javascript]')
        self.assertIn('CONFLICT',self.call('context','001','feature'))

    def test_review_note(self):
        self.project()
        self.call('remember','lesson','retry','--source','docs/vision.md','--text','Check duplicates')
        self.put('docs/vision.md','Different objective')
        self.assertIn('STALE',self.call('knowledge'))
        self.call('revise','retry','--text','New objective')
        self.assertIn('New objective',self.call('context','001','review'))
        self.call('revise','retry','--text','password=placeholder',ok=False)
        self.assertIn('New objective',self.call('context','001','review'))

    def test_area_isolation(self):
        self.call('init','Shop','fullstack','fullstack')
        self.call('handoff','001','--area','backend','--done','API','--next','Test DB','--evidence','pending')
        self.put('frontend/src/main.tsx','// UI')
        self.assertNotIn('Test DB', self.call('context','001','plan','--area','frontend'))
        self.assertIn('Test DB', self.call('context','001','review','--area','backend'))
        self.put('backend/src/main/java/example/App.java','// API')
        self.assertNotIn('Test DB', self.call('context','001','review','--area','backend'))

    def test_invalid_note_blocks_ci(self):
        self.put('knowledge/notes/issue/test.json','{}')
        self.call('ci',ok=False)
