import fs from 'node:fs';
import path from 'node:path';
import { expect, test } from '@playwright/test';

interface EnvMap {
  [key: string]: string;
}

function readEnvFile(filePath: string): EnvMap {
  const result: EnvMap = {};
  if (!fs.existsSync(filePath)) return result;
  const raw = fs.readFileSync(filePath, 'utf-8');
  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;
    const eqIdx = trimmed.indexOf('=');
    if (eqIdx === -1) continue;
    const key = trimmed.slice(0, eqIdx).trim();
    let val = trimmed.slice(eqIdx + 1).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    result[key] = val;
  }
  return result;
}

const backendEnv = readEnvFile(path.resolve(process.cwd(), '..', 'backend', '.env'));
const frontendEnv = readEnvFile(path.resolve(process.cwd(), '.env'));

const SUPABASE_URL = (backendEnv.SUPABASE_URL || frontendEnv.VITE_SUPABASE_URL || '').replace(
  /\/+$/,
  ''
);
const SUPABASE_ANON_KEY = backendEnv.SUPABASE_ANON_KEY || frontendEnv.VITE_SUPABASE_ANON_KEY || '';
const SUPABASE_SERVICE_ROLE_KEY = backendEnv.SUPABASE_SERVICE_ROLE_KEY || '';
const API_BASE_URL = (frontendEnv.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api').replace(/\/+$/, '');

const SUPABASE_PROJECT_REF = SUPABASE_URL.replace(/^https?:\/\//, '').split('.')[0] || 'project';
const SUPABASE_STORAGE_KEY = `sb-${SUPABASE_PROJECT_REF}-auth-token`;

interface SupabaseSessionPayload {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  expires_at: number;
  token_type: string;
  user: Record<string, unknown>;
}

async function mintLiveSupabaseGoogleSession(
  email: string,
  fullName: string,
  avatarUrl: string,
  existingSupabaseUserId?: string
): Promise<{ userId: string; session: SupabaseSessionPayload }> {
  let userId = existingSupabaseUserId || '';

  if (!userId) {
    const createRes = await fetch(`${SUPABASE_URL}/auth/v1/admin/users`, {
      method: 'POST',
      headers: {
        apikey: SUPABASE_SERVICE_ROLE_KEY,
        Authorization: `Bearer ${SUPABASE_SERVICE_ROLE_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        email,
        email_confirm: true,
        app_metadata: { provider: 'google', providers: ['google'] },
        user_metadata: {
          full_name: fullName,
          avatar_url: avatarUrl,
          picture: avatarUrl,
          email_verified: true,
        },
      }),
    });
    if (!createRes.ok) {
      throw new Error(`Failed creating test Supabase user: ${createRes.status} ${await createRes.text()}`);
    }
    const created = (await createRes.json()) as { id: string };
    userId = created.id;
  }

  const linkRes = await fetch(`${SUPABASE_URL}/auth/v1/admin/generate_link`, {
    method: 'POST',
    headers: {
      apikey: SUPABASE_SERVICE_ROLE_KEY,
      Authorization: `Bearer ${SUPABASE_SERVICE_ROLE_KEY}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      type: 'magiclink',
      email,
    }),
  });
  if (!linkRes.ok) {
    throw new Error(`Failed generating Supabase link: ${linkRes.status} ${await linkRes.text()}`);
  }
  const linkData = (await linkRes.json()) as {
    properties?: { hashed_token?: string };
    hashed_token?: string;
  };
  const tokenHash = linkData.properties?.hashed_token || linkData.hashed_token;
  if (!tokenHash) {
    throw new Error('Supabase generate_link did not return hashed_token.');
  }

  const verifyRes = await fetch(`${SUPABASE_URL}/auth/v1/verify`, {
    method: 'POST',
    headers: {
      apikey: SUPABASE_ANON_KEY,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      type: 'magiclink',
      token_hash: tokenHash,
    }),
  });
  if (!verifyRes.ok) {
    throw new Error(`Failed verifying Supabase link: ${verifyRes.status} ${await verifyRes.text()}`);
  }
  const session = (await verifyRes.json()) as SupabaseSessionPayload;
  if (!session.access_token || !session.refresh_token) {
    throw new Error('Supabase verify did not return access_token / refresh_token.');
  }
  if (!session.expires_at && session.expires_in) {
    session.expires_at = Math.floor(Date.now() / 1000) + session.expires_in;
  }
  return { userId, session };
}

async function deleteLiveSupabaseUser(userId: string): Promise<void> {
  if (!userId || !SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) return;
  await fetch(`${SUPABASE_URL}/auth/v1/admin/users/${userId}`, {
    method: 'DELETE',
    headers: {
      apikey: SUPABASE_SERVICE_ROLE_KEY,
      Authorization: `Bearer ${SUPABASE_SERVICE_ROLE_KEY}`,
    },
  }).catch(() => undefined);
}

test.describe('Supabase Google OAuth & Session Security E2E', () => {
  test('Continue with Google triggers live Supabase PKCE OAuth authorize redirect to Google', async ({
    page,
  }) => {
    test.setTimeout(60000);
    await page.goto('/login');

    const googleButton = page.getByRole('button', { name: /Continue with Google/i });
    await expect(googleButton).toBeVisible();

    let authorizeUrl = '';
    let authorizeLocation = '';

    page.on('response', (res) => {
      if (res.url().startsWith(`${SUPABASE_URL}/auth/v1/authorize`)) {
        authorizeUrl = res.url();
        authorizeLocation = res.headers()['location'] || '';
      }
    });

    await Promise.all([
      page.waitForURL(/accounts\.google\.com/, { timeout: 25000 }),
      googleButton.click(),
    ]);

    expect(authorizeUrl).toContain('provider=google');
    expect(authorizeUrl).toContain('redirect_to=');
    expect(decodeURIComponent(authorizeUrl)).toContain('http://localhost:5173/auth/callback');
    expect(authorizeUrl).toContain('code_challenge_method=s256');
    expect(authorizeLocation).toContain('accounts.google.com');
    expect(authorizeLocation).toContain(encodeURIComponent(`${SUPABASE_URL}/auth/v1/callback`));
  });

  test('OAuth callback cancellation, unauthorized redirect, and invalid/expired token protection', async ({
    page,
    request,
  }) => {
    test.setTimeout(60000);

    // 1. Unauthenticated protected routes redirect to /login
    await page.goto('/profile');
    await expect(page).toHaveURL(/\/login$/);
    await page.goto('/admin');
    await expect(page).toHaveURL(/\/login$/);

    // 2. User cancels consent on Google -> /auth/callback?error=access_denied
    await page.goto('/auth/callback?error=access_denied&error_description=User+denied+access');
    await expect(page.getByRole('heading', { name: 'Authentication Failed' })).toBeVisible();
    await expect(page.getByText(/Google sign-in was cancelled/i).first()).toBeVisible();

    // Still unauthenticated after failed callback
    const storedAfterCancel = await page.evaluate(() => localStorage.getItem('egov_auth_token'));
    expect(storedAfterCancel).toBeNull();
    await page.goto('/profile');
    await expect(page).toHaveURL(/\/login$/);

    // 3. Corrupt/invalid token in storage is cleared via 401 and redirects to /login
    await page.addInitScript(() => {
      // Only seed on initial navigation when marker is absent
      if (!sessionStorage.getItem('__injected_bad_tok')) {
        sessionStorage.setItem('__injected_bad_tok', '1');
        localStorage.setItem('egov_auth_token', 'invalid.jwt.token');
        localStorage.setItem('egov_auth_mode', 'local');
      }
    });
    await page.goto('/profile');
    await expect(page).toHaveURL(/\/login$/);
    const clearedBadToken = await page.evaluate(() => localStorage.getItem('egov_auth_token'));
    expect(clearedBadToken).toBeNull();

    // 4. Backend rejects unauthenticated & forged bearer tokens cleanly
    expect((await request.get(`${API_BASE_URL}/auth/me`)).status()).toBe(401);
    expect(
      (
        await request.get(`${API_BASE_URL}/auth/me`, {
          headers: { Authorization: 'Bearer tampered.invalid.jwt' },
        })
      ).status()
    ).toBe(401);
  });

  test('live Supabase ES256 Google user lifecycle: first-time sync, protected routes, returning user preservation, and logout revocation', async ({
    page,
    request,
  }) => {
    test.setTimeout(90000);
    test.skip(
      !SUPABASE_URL || !SUPABASE_ANON_KEY || !SUPABASE_SERVICE_ROLE_KEY,
      'Requires live Supabase keys in backend/.env and frontend/.env'
    );

    const uniqueEmail = `oauth.e2e.${Date.now()}@gmail.com`;
    const fullName = 'OAuth E2E Citizen';
    const avatarUrl = 'https://lh3.googleusercontent.com/a/e2e-citizen';
    let supabaseUserId = '';

    try {
      // --- PHASE A: First-time Google user login via /auth/callback ---
      const firstMint = await mintLiveSupabaseGoogleSession(uniqueEmail, fullName, avatarUrl);
      supabaseUserId = firstMint.userId;

      await page.goto('/login');
      await page.evaluate(
        ([storageKey, sessionJson]) => {
          localStorage.setItem(storageKey, sessionJson);
        },
        [SUPABASE_STORAGE_KEY, JSON.stringify(firstMint.session)]
      );

      // Navigate to OAuth callback route -> triggers /api/auth/supabase/sync with live ES256 JWT
      await page.goto('/auth/callback');
      await expect(page).toHaveURL(/\/profile$/);
      await expect(page.getByRole('heading', { name: fullName })).toBeVisible();
      await expect(page.getByText('citizen', { exact: true }).first()).toBeVisible();
      await expect(page.getByText(uniqueEmail)).toBeVisible();

      // Unauthorized RBAC: Google citizen cannot access /admin
      await page.goto('/admin');
      await expect(page).toHaveURL(/\/profile$/);

      // Bookmark a service to verify returning login preserves DB state (no duplicate account)
      await page.goto('/services/pan-card');
      await expect(page.getByRole('link', { name: 'OAuth' })).toBeVisible();
      await page.getByTitle('Bookmark service').click();
      await expect(page.getByTitle('Bookmarked')).toBeVisible();

      // --- PHASE B: Logout & backend token revocation ---
      await page.goto('/profile');
      await expect(page.getByText('Saved Government Services (1)')).toBeVisible();
      await page.getByRole('main').getByRole('button', { name: /Sign Out/i }).click();
      await expect(page).toHaveURL('/');

      await expect
        .poll(async () =>
          page.evaluate(
            (key) => ({
              token: localStorage.getItem('egov_auth_token'),
              mode: localStorage.getItem('egov_auth_mode'),
              sb: localStorage.getItem(key),
            }),
            SUPABASE_STORAGE_KEY
          )
        )
        .toEqual({ token: null, mode: null, sb: null });

      // Protected route redirects after logout
      await page.goto('/profile');
      await expect(page).toHaveURL(/\/login$/);

      // Revoked first-login Supabase token is rejected by FastAPI backend immediately
      await expect
        .poll(async () => {
          const r = await request.get(`${API_BASE_URL}/auth/me`, {
            headers: { Authorization: `Bearer ${firstMint.session.access_token}` },
          });
          return r.status();
        })
        .toBe(401);

      // --- PHASE C: Returning Google user login preserves profile & saved services ---
      const secondMint = await mintLiveSupabaseGoogleSession(
        uniqueEmail,
        fullName,
        avatarUrl,
        supabaseUserId
      );
      await page.evaluate(
        ([storageKey, sessionJson]) => {
          localStorage.setItem(storageKey, sessionJson);
        },
        [SUPABASE_STORAGE_KEY, JSON.stringify(secondMint.session)]
      );

      await page.goto('/auth/callback');
      await expect(page).toHaveURL(/\/profile$/);
      await expect(page.getByText('Saved Government Services (1)')).toBeVisible();

      // Clean final logout
      await page.getByRole('main').getByRole('button', { name: /Sign Out/i }).click();
      await expect(page).toHaveURL('/');
    } finally {
      await deleteLiveSupabaseUser(supabaseUserId);
    }
  });
});
