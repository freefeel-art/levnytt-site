#!/usr/bin/env node
/**
 * LevNytt.se — One-Time Localhost OAuth Helper for pengsamlare@gmail.com
 *
 * Authorizes a dedicated Google Cloud OAuth Desktop/Web client owned by
 * pengsamlare@gmail.com with minimal required scopes:
 *   - https://www.googleapis.com/auth/webmasters.readonly  (GSC sc-domain:levnytt.se)
 *   - https://www.googleapis.com/auth/gmail.readonly       (Read NeoLife / hej@levnytt.se)
 *   - https://www.googleapis.com/auth/gmail.send           (Guarded replies from hej@levnytt.se)
 *   - https://www.googleapis.com/auth/gmail.settings.basic (Read sendAs alias verification status)
 *
 * Saves strictly chmod 600 to ~/.config/levnytt/pengsamlare-google-ops.json
 * and verifies that the authenticated Gmail account is EXACTLY pengsamlare@gmail.com.
 * Never prints client secrets or tokens.
 *
 * Usage:
 *   node scripts/levnytt-google-oauth-setup.mjs --client-json=/path/to/client_secret.json
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const EXPECTED_ACCOUNT = 'pengsamlare@gmail.com';
const OUT_FILE = '/home/Yampales/.config/levnytt/pengsamlare-google-ops.json';
const PORT = 8767;
const REDIRECT_URI = `http://127.0.0.1:${PORT}/oauth2callback`;
const SCOPES = [
  'https://www.googleapis.com/auth/webmasters.readonly',
  'https://www.googleapis.com/auth/gmail.readonly',
  'https://www.googleapis.com/auth/gmail.send',
  'https://www.googleapis.com/auth/gmail.settings.basic',
];

function loadClient(filePath) {
  const raw = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  const node = raw.installed || raw.web || raw;
  if (!node.client_id || !node.client_secret) {
    throw new Error('Invalid Google OAuth client JSON (missing client_id or client_secret)');
  }
  return {
    client_id: node.client_id,
    client_secret: node.client_secret,
    token_uri: node.token_uri || 'https://oauth2.googleapis.com/token',
  };
}

async function main() {
  const clientArg = process.argv.find((a) => a.startsWith('--client-json='))?.slice('--client-json='.length);
  if (!clientArg || !fs.existsSync(clientArg)) {
    console.error('Usage: node scripts/levnytt-google-oauth-setup.mjs --client-json=/path/to/client_secret.json');
    process.exit(1);
  }
  const client = loadClient(clientArg);
  const state = crypto.randomBytes(16).toString('hex');
  const authUrl = new URL('https://accounts.google.com/o/oauth2/v2/auth');
  authUrl.searchParams.set('client_id', client.client_id);
  authUrl.searchParams.set('redirect_uri', REDIRECT_URI);
  authUrl.searchParams.set('response_type', 'code');
  authUrl.searchParams.set('scope', SCOPES.join(' '));
  authUrl.searchParams.set('access_type', 'offline');
  authUrl.searchParams.set('prompt', 'consent');
  authUrl.searchParams.set('login_hint', EXPECTED_ACCOUNT);
  authUrl.searchParams.set('state', state);

  const server = http.createServer(async (req, res) => {
    try {
      const u = new URL(req.url, `http://127.0.0.1:${PORT}`);
      if (u.pathname !== '/oauth2callback') {
        res.writeHead(404);
        res.end('Not found');
        return;
      }
      if (u.searchParams.get('state') !== state) {
        res.writeHead(400);
        res.end('State mismatch');
        return;
      }
      const code = u.searchParams.get('code');
      if (!code) {
        res.writeHead(400);
        res.end('Missing authorization code');
        return;
      }
      const tokRes = await fetch(client.token_uri, {
        method: 'POST',
        body: new URLSearchParams({
          code,
          client_id: client.client_id,
          client_secret: client.client_secret,
          redirect_uri: REDIRECT_URI,
          grant_type: 'authorization_code',
        }),
      });
      if (!tokRes.ok) throw new Error(`Token exchange failed: HTTP ${tokRes.status}`);
      const tok = await tokRes.json();
      if (!tok.refresh_token) throw new Error('Google did not return a refresh_token; retry with prompt=consent');

      const profRes = await fetch('https://gmail.googleapis.com/gmail/v1/users/me/profile', {
        headers: { Authorization: `Bearer ${tok.access_token}` },
      });
      if (!profRes.ok) throw new Error(`Profile verification failed: HTTP ${profRes.status}`);
      const prof = await profRes.json();
      if (String(prof.emailAddress || '').toLowerCase() !== EXPECTED_ACCOUNT) {
        throw new Error(`Expected ${EXPECTED_ACCOUNT} but authorized ${prof.emailAddress}; refusing to save.`);
      }

      fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true, mode: 0o700 });
      const payload = {
        account: EXPECTED_ACCOUNT,
        client_id: client.client_id,
        client_secret: client.client_secret,
        token_uri: client.token_uri,
        refresh_token: tok.refresh_token,
        scopes: SCOPES,
        saved_at: new Date().toISOString(),
      };
      fs.writeFileSync(OUT_FILE, JSON.stringify(payload, null, 2) + '\n', { mode: 0o600 });
      fs.chmodSync(OUT_FILE, 0o600);

      res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('LevNytt Google OAuth authorized for pengsamlare@gmail.com. You may close this tab.');
      console.log(`SAVED_OK: ${OUT_FILE} (account=${EXPECTED_ACCOUNT}, chmod=600)`);
      server.close(() => process.exit(0));
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end(`OAuth setup failed: ${err.message}`);
      console.error(`OAUTH_ERROR: ${err.message}`);
      server.close(() => process.exit(1));
    }
  });

  server.listen(PORT, '127.0.0.1', () => {
    console.log('OPEN_AUTH_URL:', authUrl.toString());
  });
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
