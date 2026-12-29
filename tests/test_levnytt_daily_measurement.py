import datetime as dt
import sys,unittest,json,tempfile
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import levnytt_official_continuous as m
import levnytt_notebook as n

class DailyMeasurement(unittest.TestCase):
 def test_native_overview_preserves_its_period_and_missing_values(self):
  body='Last 30 days: Nov 28, 2026 – Dec 27, 2026\nViews\nViews\n\u200b\n660\n100%\nViews trend\nViewers\n571\nFollows\nFollows\n0\nContent interactions\n0\nWatch time\n17m 28s'
  result=m.native_overview_metrics(body)
  self.assertEqual(result['views'],660);self.assertEqual(result['viewers'],571)
  self.assertEqual(result['threeSecondViews'],'NOT VERIFIED')
  self.assertEqual(result['watchTime'],'17m 28s');self.assertIn('Dec 27',result['period'])
 def test_accepted_upload_receipt_survives_missing_url(self):
  response=type('Response',(),{'stdout':'{"fileId":"accepted-native-id"}\nHTTP_CODE:201','returncode':0})()
  with tempfile.TemporaryDirectory() as td:
   receipt=Path(td)/'receipt.json'
   with patch.object(m.subprocess,'run',return_value=response):
    with self.assertRaises(RuntimeError):m.upload_media('not-a-real-token',Path(td)/'image.jpg','test.jpg',receipt)
   self.assertEqual(json.loads(receipt.read_text())['nativeResponse']['fileId'],'accepted-native-id')
 def test_closed_local_ranges_across_dst(self):
  today=dt.date(2027,3,29)
  current=m.measurement_range(today,7);previous=m.measurement_range(today,7,True)
  start=dt.datetime.fromisoformat(current['startDate']);end=dt.datetime.fromisoformat(current['endDate'])
  self.assertEqual(start.astimezone(m.TZ_SE).date(),dt.date(2027,3,22))
  self.assertEqual(end.astimezone(m.TZ_SE).date(),dt.date(2027,3,28))
  self.assertLess(dt.datetime.fromisoformat(previous['endDate']),start)
 def test_missing_pack_does_not_remove_real_defects(self):
  issues=[{'code':'PACK_MISSING'},{'code':'WRONG_VOLUME'},{'code':'SPECIES_VS_STRAIN'},{'code':'PACK_NOT_OFFICIAL'}]
  self.assertEqual([x['code'] for x in n.blocking_content_issues(issues)],['WRONG_VOLUME','SPECIES_VS_STRAIN','PACK_NOT_OFFICIAL'])
 def test_no_winner_from_aggregate_or_one_day(self):
  pub={'facebook':[{'publishedAt':'2026-12-28T08:00:00Z'}]*8}
  self.assertEqual(m.measurement_decision(pub,{'7':{'httpStatus':200}})['boundedPreferences'],[])
  observations=[{'channel':'facebook','postId':str(i),'checkpoint':24,'origin':'notebooklm' if i<4 else 'official',
     'publishedAt':'2026-12-28T08:00:00Z','metrics':{'views':100 if i<4 else 2}} for i in range(8)]
  self.assertEqual(m.measurement_decision(pub,{},observations)['boundedPreferences'],[])
  for i,row in enumerate(observations):row['publishedAt']=f'2026-12-{25+i%4:02}T08:00:00Z'
  result=m.measurement_decision(pub,{},observations)
  self.assertEqual(result['boundedPreferences'][0]['cohorts'][0]['value'],'notebooklm')
  self.assertEqual(result['cadence'],'preserve_owner_08_12_18')
 def test_native_missing_metric_is_not_zero_and_ambiguous_match_is_held(self):
  p={'_id':'a','summary':'Test caption','publishedAt':'2026-12-28T08:00:00Z','media':[]}
  cells=['','Test caption\nPhoto\nLevNytt','Mon Dec 28, 9:00am','','‑‑','12','8','0','0','0','0','0','0','‑‑','‑‑','‑‑','0','‑‑']
  rows=[{'cells':cells}];now=dt.datetime(2026,12,29,8,tzinfo=dt.timezone.utc)
  observed=m.native_post_observations(rows,{'facebook':[p]},now)
  self.assertEqual(observed[0]['metrics']['views'],12)
  self.assertEqual(observed[0]['metrics']['linkClicks'],'NOT VERIFIED')
  self.assertEqual(observed[0]['checkpoint'],24)
  self.assertEqual(m.native_post_observations(rows,{'facebook':[p,{**p,'_id':'b'}]},now),[])
  self.assertEqual(m.native_post_observations([{'cells':cells[:-1]}],{'facebook':[p]},now),[])

if __name__=='__main__':unittest.main()
