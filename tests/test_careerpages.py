import unittest
from unittest.mock import patch
from collector.careerpages import parse_page,allowed
from collector.classifier import normalize
from collector.adapters import fetch
from collector.main import merge
class CareerPageTests(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(company='Example',board='example',source='careerpage',market='Sri Lanka',cards_xpath='//article',title_xpath='./h3',location_xpath='./p',metadata_xpath='./p',link_xpath='./a/@href')
    def test_role_cards(self):
        page='<article><h3>UI/UX Designer</h3><p>Remote (Sri Lanka), Full-time</p><a href="/jobs/design">Apply</a></article><article><h3>Backend Engineer</h3><p>Colombo</p></article>'
        j=list(parse_page(page,'https://example.com/careers',self.cfg))
        self.assertEqual(len(j),1)
        self.assertEqual(j[0]['url'],'https://example.com/jobs/design')
        self.assertEqual(normalize(j[0],self.cfg,'2026-12-18T00:00:00+00:00')['eligibleCountries'],['LK'])
    def test_same_careers_url_distinct_roles(self):
        page='<article><h3>UI/UX Designer</h3><p>Colombo</p></article><article><h3>UX Researcher</h3><p>Colombo</p></article>'
        jobs=[normalize(j,self.cfg,'2026-12-18T00:00:00+00:00') for j in parse_page(page,'https://example.com/careers',self.cfg)]
        self.assertEqual(len([x for x in merge([],[(jobs[0]['sourceKey'],jobs,{})],'2026-12-18') if not x.get('duplicateOf')]),2)
    def test_unrecognized_markup(self):
        with self.assertRaises(ValueError):list(parse_page('<h1>Company</h1>','https://example.com/careers',self.cfg))
    @patch('collector.careerpages.get_text')
    def test_robots_prohibition(self,get):
        get.return_value=('User-agent: *\nDisallow: /careers\n','https://example.com/robots.txt','')
        with self.assertRaises(ValueError):allowed('https://example.com/careers')
    def test_unknown_country_not_inferred(self):
        cfg={**self.cfg,'allow_unknown_location':True}
        page='<article><h3>UX Designer</h3><p>Remote</p></article>'
        raw=list(parse_page(page,'https://example.com/careers',cfg))[0]
        j=normalize(raw,cfg,'2026-12-18T00:00:00+00:00')
        self.assertEqual(j['eligibleCountries'],[])
        self.assertEqual(j['remoteScope'],'Not specified')
    def test_jsonld_expiry(self):
        page='<script type="application/ld+json">{"@type":"JobPosting","title":"UX Designer","validThrough":"2000-01-01","url":"https://example.com/jobs/1"}</script>'
        self.assertEqual(list(parse_page(page,'https://example.com/careers',{'format':'jsonld'})),[])
    @patch('collector.adapters.get_json')
    def test_smartrecruiters(self,get):
        get.return_value={'totalFound':1,'content':[{'id':'123','name':'UX Designer','visibility':'PUBLIC','location':{'city':'Colombo','country':'lk','hybrid':True},'typeOfEmployment':{'label':'Full-time'}}]}
        rows=fetch('smartrecruiters','example',config={'country':'LK'})
        self.assertEqual(rows[0]['country'],'LK')
        self.assertEqual(rows[0]['workplace'],'Hybrid')
        self.assertIn('destination=PUBLIC',get.call_args[0][0])
