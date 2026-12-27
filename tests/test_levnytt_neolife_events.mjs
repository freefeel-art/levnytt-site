import test from 'node:test';
import assert from 'node:assert/strict';
import {
  classifyEventEmail,
  parseSwedishEventDateTime,
  extractCleanPublicLink,
  selectOfficialEventImage,
  buildSwedishEventPosts,
  stockholmWallTimeToUtcIso,
} from '../scripts/levnytt_neolife_events.mjs';

test('stockholmWallTimeToUtcIso handles CET winter and CEST summer accurately', () => {
  assert.equal(stockholmWallTimeToUtcIso(2027, 1, 7, 18, 0), '2027-01-07T17:00:00.000Z');
  assert.equal(stockholmWallTimeToUtcIso(2027, 7, 10, 18, 0), '2027-07-10T16:00:00.000Z');
});

test('parseSwedishEventDateTime parses Dec->Jan year rollover and Sweden time', () => {
  const dt = parseSwedishEventDateTime(
    '7 januari: Discover NeoLife - upptäck dina möjligheter!',
    'Torsdag 7 januari kl. 18:00\nGäster är välkomna!',
    'Dec 22, 2026, 10:01 AM'
  );
  assert.equal(dt.dateKey, '2027-01-07');
  assert.equal(dt.timeLocal, '18:00');
  assert.equal(dt.startUtcIso, '2027-01-07T17:00:00.000Z');
});

test('classifyEventEmail approves Discover NeoLife public webinar and strips personal mailchimp links', () => {
  const thread = {
    subject: '7 januari: Discover NeoLife - upptäck dina möjligheter!',
    date: 'Dec 22, 2026, 10:01 AM',
    bodyText: 'Torsdag 7 januari kl. 18:00\nKlicka på nedan länk för att delta i mötet:\nhttps://us02web.zoom.us/j/81452248668\nVälkommen till en presentation om affärsmöjligheten med Thomas Henningsson.\nGäster är välkomna!',
    links: [
      { text: 'https://us02web.zoom.us/j/81452248668', href: 'https://us.list-manage.com/qBCr1qtV6Xe?e=b040c35de7' },
      { text: 'unsubscribe', href: 'https://neolife.us16.list-manage.com/unsubscribe?e=b040c35de7' },
    ],
    imgs: [
      { src: 'https://ci3.googleusercontent.com/meips/xxx#https://mcusercontent.com/42eaca09d5ca4e37e5d67fdde/images/9e8d4190-af01-3c14-76da-475f92602caa.png', w: 482, h: 106 },
      { src: 'https://ci3.googleusercontent.com/meips/yyy#https://mcusercontent.com/42eaca09d5ca4e37e5d67fdde/images/b2500ac0-db6b-67cc-8da5-ecc390a01a67.png', w: 791, h: 531 },
    ],
  };
  const cls = classifyEventEmail(thread, new Date('2026-12-27T06:00:00Z'));
  assert.equal(cls.isPublicEvent, true);
  assert.equal(cls.isFuture, true);
  assert.equal(cls.joinLink, 'https://us02web.zoom.us/j/81452248668');
  assert.equal(cls.officialImage.url, 'https://mcusercontent.com/42eaca09d5ca4e37e5d67fdde/images/b2500ac0-db6b-67cc-8da5-ecc390a01a67.png');
  assert.equal(cls.levnyttPage, 'https://levnytt.se/neolife-affarsmojlighet');

  const posts = buildSwedishEventPosts(cls);
  assert.ok(posts.facebook.advance.startsWith('Reklam: LevNytt'));
  assert.ok(posts.facebook.advance.includes('https://us02web.zoom.us/j/81452248668'));
  assert.ok(!posts.facebook.advance.includes('Segersjovagen'));
  assert.ok(!posts.facebook.advance.includes('Avfölj'));
  assert.ok(!posts.facebook.advance.includes('b040c35de7'));
  assert.ok(!posts.facebook.advance.includes('—'));
});

test('classifyEventEmail strictly blocks internal distributor events and closed trainings', () => {
  const samples = [
    { subject: 'Goda nyheter! Förlängd anmälningstid till Kick Off Riga!', bodyText: 'Starta 2027 tillsammans med din NeoLife-gemenskap!' },
    { subject: '16 december! NeoLife-veckomöte – var med och utvecklas!', bodyText: 'Välkommen på veckomöte.' },
    { subject: '15 december – Månadens Utmärkelsemöte!', bodyText: 'Fira framgångar.' },
    { subject: '3 december – Delta i månadens återförsäljarmöte för Europa!', bodyText: 'Återförsäljarmöte.' },
    { subject: 'Imorgon! 2 december – Delta i Foundations of Success Academy!', bodyText: 'Utbildning för distributörer.' },
    { subject: 'NeoLife-kontoret stängt under helgdagarna', bodyText: 'Stängt 31 december.' },
  ];
  for (const s of samples) {
    const res = classifyEventEmail(s, new Date('2026-12-27T06:00:00Z'));
    assert.equal(res.isPublicEvent, false, `Expected internal block for: ${s.subject}`);
  }
});

test('extractCleanPublicLink ignores personal list-manage URLs', () => {
  const link = extractCleanPublicLink('Se länk nedan', [
    { text: 'ANMÄL DIG NU', href: 'https://us.list-manage.com/ZhTBx2G2nXs?e=b040c35de7&c2id=abc' },
  ]);
  assert.equal(link, null);
});

test('selectOfficialEventImage skips 1x1 pixels, header logo, and social icons', () => {
  const img = selectOfficialEventImage([
    { src: 'https://ci3.googleusercontent.com/x#https://us.list-manage.com/pixel', w: 1, h: 1 },
    { src: 'https://ci3.googleusercontent.com/x#https://cdn-images.mailchimp.com/icons/social-block-v3/facebook-icon.png', w: 80, h: 80 },
    { src: 'https://ci3.googleusercontent.com/x#https://mcusercontent.com/42eaca09d5ca4e37e5d67fdde/images/9e8d4190-af01-3c14-76da-475f92602caa.png', w: 482, h: 106 },
  ]);
  assert.equal(img, null);
});
