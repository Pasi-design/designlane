import unittest
from unittest.mock import patch
from collector.adapters import fetch
from collector.classifier import normalize,is_design,canonical_url
from collector.main import merge
NOW='2026-12-18T00:00:00+00:00'
COMPANY={'company':'Example','source':'greenhouse','board':'example'}
def job(**kw):
    return normalize(dict(external_id='1',title='Senior Product Designer',location='Remote — Sri Lanka',description='Prototyping and Figma',url='https://example.com/jobs/1',workplace='Remote',**kw),COMPANY,NOW)
class TestCollector(unittest.TestCase):
    def test_classifier(self):
        j=job()
        self.assertEqual(j['eligibleCountries'],['LK'])
        self.assertEqual(j['workplace'],'Remote')
        self.assertEqual(j['seniority'],'Senior')
        self.assertIn('Figma',j['skills'])
        self.assertFalse(is_design('Backend Engineer, End-user Experience Platform'))
        self.assertFalse(is_design('Fashion Designer'))
        self.assertFalse(is_design('Software Engineer - UX Platform'))
    def test_scope(self):
        raw=dict(external_id='2',title='UX Designer',location='Remote',description='',url='https://example.com/jobs/2',workplace='Remote')
        self.assertEqual(normalize(raw,COMPANY,NOW)['remoteScope'],'Not specified')
        raw['location']='Remote — Worldwide'
        self.assertEqual(normalize(raw,COMPANY,NOW)['remoteScope'],'Worldwide')
        raw['description']='Candidates must be based in the United States.'
        self.assertEqual(normalize(raw,COMPANY,NOW)['remoteScope'],'Not specified')
        raw['location']='London; Remote in Canada'
        raw['description']=''
        self.assertEqual(normalize(raw,COMPANY,NOW)['eligibleCountries'],['CA'])
        raw['workplace']='hybrid'
        self.assertEqual(normalize(raw,COMPANY,NOW)['workplace'],'Hybrid')
    def test_unsafe_link(self):
        self.assertIsNone(normalize(dict(external_id='1',title='UX Designer',url='javascript:alert(1)'),COMPANY,NOW))
    def test_merge_failure_and_closure(self):
        j=job();key=j['sourceKey']
        stale=merge([j],[(key,None,{})],NOW)
        self.assertEqual(stale[0]['status'],'stale')
        self.assertEqual(stale[0]['missingCount'],0)
        missing=merge(stale,[(key,[],{})],NOW)
        self.assertEqual(missing[0]['status'],'stale')
        closed=merge(missing,[(key,[],{})],NOW)
        self.assertEqual(closed[0]['status'],'closed')
        recovered=merge(closed,[(key,[dict(j,verifiedAt='later')],{})],NOW)
        self.assertEqual(recovered[0]['status'],'active')
        self.assertEqual(recovered[0]['firstSeen'],NOW)
    def test_dedup(self):
        j=job(); j2=dict(j,id='second',url=j['url']+'?utm_source=foo')
        out=merge([],[('x',[j,j2],{})],NOW)
        self.assertEqual(sum(not x.get('duplicateOf') for x in out),1)
        self.assertEqual(canonical_url(j['url']),canonical_url(j2['url']))
    @patch('collector.adapters.get_json')
    def test_adapters(self,get):
        get.return_value={'jobs':[dict(id=1,title='UX Designer',location={'name':'Colombo'},absolute_url='https://example.com/1')]}
        self.assertEqual(fetch('greenhouse','test')[0]['location'],'Colombo')
        get.return_value=[dict(id='1',text='UX Designer',categories={'location':'Remote','allLocations':['Remote','Sri Lanka']},workplaceType='remote',hostedUrl='https://example.com/2')]
        self.assertEqual(fetch('lever','test')[0]['workplace'],'remote')
        get.return_value={'jobs':[dict(id='1',title='UX Designer',location='Remote',isRemote=True,isListed=True,jobUrl='https://example.com/3'),dict(id='2',isListed=False)]}
        self.assertEqual(len(fetch('ashby','test')),1)
        self.assertEqual(fetch('ashby','test')[0]['workplace'],'Remote')
if __name__=='__main__':unittest.main()
