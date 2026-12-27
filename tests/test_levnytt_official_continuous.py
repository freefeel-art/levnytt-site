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
            self.assertIn('Segersjovagen 2, 14761 Uttran, Sweden', c['summary'])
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
        # 2027-01-10 already has 2 FB posts -> 0 added
        self.assertNotIn('2027-01-10', fb_days)
        # 2027-01-11 has 1 owner FB post -> 1 official added (= 2/day)
        self.assertEqual(fb_days.count('2027-01-11'), 1)
        # Empty IG days get 1 official post each (leaving 2nd slot open for Owner/NotebookLM)
        self.assertEqual(ig_days.count('2027-01-12'), 1)
        # 2027-01-13 has 1 official PIN post > 2 days ahead -> 0 added (2nd slot stays open for Owner/NotebookLM)
        self.assertNotIn('2027-01-13', pin_days)


if __name__ == '__main__':
    unittest.main()
