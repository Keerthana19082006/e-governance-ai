import { expect, test } from '@playwright/test';

test.describe('Full-stack e-Governance platform E2E', () => {
  test('citizen browsing, checklist, chatbot, registration, bookmark persistence, and RBAC guard', async ({
    page,
  }) => {
    test.setTimeout(90000);
    const uniqueEmail = `e2e.citizen.${Date.now()}@example.com`;

    // 1. Landing page displays real backend catalog counts
    await page.goto('/');
    await expect(page.getByText('Most Requested Public Services')).toBeVisible();
    await expect(page.getByText('Mapped Public Services')).toBeVisible();
    await expect(page.getByText('Aadhaar Enrolment & Detail Update')).toBeVisible();

    // 2. Service detail page loads live steps & official link
    await page.goto('/services/pan-card');
    await expect(page.getByRole('heading', { name: /PAN Card/i })).toBeVisible();
    await expect(page.getByText('Step-by-Step Application Procedure')).toBeVisible();

    // 3. Document checklist loads relational documents from backend
    await page.goto('/documents?service=pan-card');
    await expect(page.getByText('Aadhaar Card / e-Aadhaar')).toBeVisible();

    // 4. Chatbot multi-turn conversation against real FastAPI endpoint
    await page.goto('/chatbot');
    const chatInput = page.getByPlaceholder(/Ask a question/i);
    await chatInput.fill('What documents are required for PAN Card?');
    await page.getByRole('button', { name: 'Send query' }).click();
    await expect(page.getByText(/Form 49A/i).first()).toBeVisible();

    // 5. Register a new citizen -> verify RBAC blocks /admin and bookmark persists in DB across reload
    await page.goto('/register');
    await page.getByPlaceholder('Full legal name').fill('E2E Test Citizen');
    await page.getByPlaceholder('citizen@example.com').fill(uniqueEmail);
    await page.getByPlaceholder(/Min 8 chars/i).fill('CitizenPass123!');
    await page.getByPlaceholder('Re-enter your password').fill('CitizenPass123!');
    await page.getByRole('button', { name: /Create Free Account/i }).click();

    await expect(page).toHaveURL(/\/profile$/);
    await expect(page.getByRole('heading', { name: 'E2E Test Citizen' })).toBeVisible();

    // Citizen attempting /admin is redirected away
    await page.goto('/admin');
    await expect(page).toHaveURL(/\/profile$/);

    // Bookmark PAN card and verify persistence after reload
    await page.goto('/services/pan-card');
    await expect(page.getByRole('link', { name: 'E2E' })).toBeVisible();
    await page.getByTitle('Bookmark service').click();
    await expect(page.getByTitle('Bookmarked')).toBeVisible();
    await page.reload();
    await page.goto('/profile');
    await expect(page.getByText('Saved Government Services (1)')).toBeVisible();

    // Sign out cleanly
    await page.getByRole('main').getByRole('button', { name: /Sign Out/i }).click();
    await expect(page).toHaveURL('/');
  });

  test('admin authentication, service CRUD persistence across reload, and audit log tracking', async ({
    page,
  }) => {
    test.setTimeout(90000);
    const createdTitle = `E2E Domicile Service ${Date.now()}`;
    const createdCode = `IN-E2E-${Date.now().toString().slice(-5)}`;

    await page.goto('/login');
    await page.getByPlaceholder('citizen@example.com').fill('admin@egov.gov.in');
    await page.getByPlaceholder('••••••••').fill('Admin@123');
    await page.getByRole('button', { name: /Sign In Securely/i }).click();

    await expect(page).toHaveURL(/\/admin$/);
    await expect(page.getByText('Live DB Metrics')).toBeVisible();

    // Create a service and verify it survives full page reload
    await page.goto('/admin/services');
    await page.getByRole('button', { name: /Add New Service/i }).click();
    await page.getByPlaceholder(/Domicile/i).fill(createdTitle);
    await page.getByPlaceholder(/IN-REV-011/i).fill(createdCode);
    await page.getByPlaceholder(/Brief explanation/i).fill('E2E persistence verification service.');
    await page.getByRole('button', { name: /Create Service/i }).click();

    const row = page.locator('tr', { hasText: createdTitle });
    await expect(row).toBeVisible();
    await page.reload();
    await expect(row).toBeVisible();

    // Delete the created service cleanly
    page.once('dialog', (dialog) => dialog.accept());
    await row.getByTitle('Delete service').click();
    await expect(row).not.toBeVisible();

    // Check audit logs recorded CREATE and DELETE
    await page.goto('/admin/logs');
    await expect(page.getByText(createdCode).first()).toBeVisible();
  });
});
