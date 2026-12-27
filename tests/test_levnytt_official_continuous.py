import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, '/home/Yampales/levnytt-site/scripts')
import levnytt_official_continuous as mod


class TestLevnyttOfficialContinuous(unittest.TestCase):
    def test_all_curated_units_pass_ab_only_and_page_validation(self):
        reg = mod.load_registry()
        self.assertGreaterEqual(len(reg), 280)
        for u in mod.CURATED_OFFICIAL_UNITS:
            errs = mod.validate_unit_compliance(u, reg)
            self.assertEqual(errs, [], f"Unit {u['unitKey']} failed compliance: {errs}")
            img = mod.resolve_unit_image(u)
            self.assertIsNotNone(img, f"Missing image for {u['unitKey']}")
            self.assertTrue(img.is_file(), f"Image not found on disk: {img}")

    def test_class_c_and_d_are_deterministically_blocked(self):
        reg = mod.load_registry()
        c_item = next(r['id'] for r in reg.values() if r['classification'] == 'C')
        d_item = next(r['id'] for r in reg.values() if r['classification'] == 'D')
        bad_c = {'registryIds': [c_item], 'levnyttSlug': 'neolife-pro-vitality', 'title': 'Test', 'body': 'Body'}
        bad_d = {'registryIds': [d_item], 'levnyttSlug': 'neolife-pro-vitality', 'title': 'Test', 'body': 'Body'}
        self.assertTrue(any('forbidden_class' in e for e in mod.validate_unit_compliance(bad_c, reg)))
        self.assertTrue(any('forbidden_class' in e for e in mod.validate_unit_compliance(bad_d, reg)))

    def test_copy_contains_required_disclosures_and_no_em_dash(self):
        u = mod.CURATED_OFFICIAL_UNITS[0]
        for ch in ('facebook', 'instagram', 'pinterest'):
            c = mod.build_channel_copy(u, ch)
            self.assertIn('Reklam', c['summary'])
            self.assertIn('Jarmo Halonen', c['summary'])
            self.assertNotIn('Segersjovagen', c['summary'])
            self.assertNotIn('Avfölj', c['summary'])
            self.assertIn('LevNytt', c['summary'])
            self.assertNotIn('—', c['summary'])

    def test_calendar_planner_respects_existing_posts_and_leaves_room_for_owner(self):
        today = dt.date(2027, 1, 10)
        now_utc = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)
        live = {
            'facebook': [
                {'_id': 'owner-1', 'scheduleDate': '2027-01-10T08:00:00.000Z', 'summary': 'Owner morning'},
                {'_id': 'owner-2', 'scheduleDate': '2027-01-10T15:30:00.000Z', 'summary': 'Owner afternoon'},
                {'_id': 'owner-3', 'scheduleDate': '2027-01-11T08:00:00.000Z', 'summary': 'Owner morning'},
            ],
            'instagram': [],
            'pinterest': [
                {'_id': 'official-already', 'scheduleDate': '2027-01-13T10:30:00.000Z', 'summary': 'Official post'},
            ],
        }
        state = {'scheduledPosts': {'k1': {'postId': 'official-already'}}}
        slots = mod.plan_slots_for_horizon(live, state, today, horizon_days=4, now_utc=now_utc)
        fb_days = [s['day'] for s in slots if s['channel'] == 'facebook']
        ig_days = [s['day'] for s in slots if s['channel'] == 'instagram']
        pin_days = [s['day'] for s in slots if s['channel'] == 'pinterest']
        # January has 3 slots: 2 existing FB posts leave the noon discovery window
        self.assertIn('2027-01-10', fb_days)
        # 2027-01-11 has 1 owner FB post -> 1 official added (= 2/day)
        self.assertEqual(fb_days.count('2027-01-11'), 1)
        # Empty IG days get 1 official post each (leaving 2nd slot open for Owner/NotebookLM)
        self.assertEqual(ig_days.count('2027-01-12'), 1)
        # 2027-01-13 has 1 official PIN post > 2 days ahead -> 0 added (2nd slot stays open for Owner/NotebookLM)
        self.assertNotIn('2027-01-13', pin_days)

    def test_january_compaction_preserves_events_ids_and_orders(self):
        import json
        posts=json.loads((mod.JANUARY_RECEIPTS/'all-scheduled-before.json').read_text())
        plan=mod.plan_january_calendar(posts)
        expected={p['_id'] for p in posts if any(a in mod.ACCOUNTS.values() for a in p['accountIds'])}
        self.assertEqual(set(plan['posts']),expected)
        for ch,aid in mod.ACCOUNTS.items():
            rows=[p for p in plan['posts'].values() if p['channel']==ch]
            stamps=[p['scheduleDate'] for p in rows]
            self.assertEqual(len(stamps),len(set(stamps)))
            parts=[p for p in rows if p['series']]
            self.assertTrue(all(p['scheduleDate'].startswith('2027-01') for p in parts))
            sequence=[p['series'][0] for p in sorted(parts,key=lambda p:p['scheduleDate'])]
            self.assertEqual(sequence,sorted(sequence))
            self.assertGreaterEqual(len(plan['notebooklmReservedSlots'][ch]),12)
        for p in posts:
            if mod.content_origin(p)=='public_event':
                self.assertEqual(plan['posts'][p['_id']]['scheduleDate'],p['scheduleDate'])

    def test_priced_offer_footer_is_preserved(self):
        text='Reklam: LevNytt. Köp nu, 525 kr. Segersjovagen 2, 14761 Uttran, Sweden.'
        self.assertEqual(mod.social_summary({'summary':text}),text)

    def test_reserved_noon_and_full_day_are_not_filled(self):
        day=dt.date(2027,1,6)
        state={'notebooklmReservedSlots':{'facebook':['2027-01-06T12:00']}}
        self.assertEqual(mod.plan_slots_for_horizon({'facebook':[]},state,day,1,dt.datetime(2027,1,1,tzinfo=dt.timezone.utc)),[])

    def test_unknown_label_id_is_blocked(self):
        u={**mod.CURATED_OFFICIAL_UNITS[0],'registryIds':['LBL-UNKNOWN']}
        self.assertTrue(mod.validate_unit_compliance(u,mod.load_registry()))


if __name__ == '__main__':
    unittest.main()
