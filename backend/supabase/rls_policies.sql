-- Supabase PostgreSQL Row Level Security (RLS) & Privilege Escalation Protection
-- Applied automatically by Alembic revision 003 on PostgreSQL, or runnable in Supabase SQL Editor.

-- 1. Authoritative server-side admin check (never trusts client-writable JWT user_metadata)
CREATE OR REPLACE FUNCTION public.is_admin_user()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.users u
        WHERE u.supabase_uid = auth.uid()::text
          AND u.role = 'admin'
          AND u.is_active = true
    );
$$;

-- 2. Trigger preventing non-privileged PostgREST callers from mutating role or is_active directly
CREATE OR REPLACE FUNCTION public.prevent_user_privilege_escalation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF current_user IN ('anon', 'authenticated') THEN
        IF NEW.role IS DISTINCT FROM OLD.role OR NEW.is_active IS DISTINCT FROM OLD.is_active THEN
            RAISE EXCEPTION 'Forbidden: role and account status can only be modified by server administrators';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_prevent_user_privilege_escalation ON public.users;
CREATE TRIGGER trg_prevent_user_privilege_escalation
BEFORE UPDATE ON public.users
FOR EACH ROW
EXECUTE FUNCTION public.prevent_user_privilege_escalation();

-- 3. Enable RLS across all application tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_saved_services ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.refresh_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.revoked_access_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.government_services ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.application_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_faqs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_centers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_audit_logs ENABLE ROW LEVEL SECURITY;

-- 4. Users policies (self read/update or admin)
DROP POLICY IF EXISTS users_select_own_or_admin ON public.users;
CREATE POLICY users_select_own_or_admin ON public.users
    FOR SELECT TO authenticated
    USING (supabase_uid = auth.uid()::text OR public.is_admin_user());

DROP POLICY IF EXISTS users_update_own ON public.users;
CREATE POLICY users_update_own ON public.users
    FOR UPDATE TO authenticated
    USING (supabase_uid = auth.uid()::text)
    WITH CHECK (supabase_uid = auth.uid()::text);

-- 5. User saved services (strict owner isolation)
DROP POLICY IF EXISTS saved_services_owner_all ON public.user_saved_services;
CREATE POLICY saved_services_owner_all ON public.user_saved_services
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.users u
            WHERE u.id = user_saved_services.user_id
              AND u.supabase_uid = auth.uid()::text
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.users u
            WHERE u.id = user_saved_services.user_id
              AND u.supabase_uid = auth.uid()::text
        )
    );

-- 6. Public catalog tables (active read for anon/authenticated, admin write only)
DROP POLICY IF EXISTS services_public_read ON public.government_services;
CREATE POLICY services_public_read ON public.government_services
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR public.is_admin_user());

DROP POLICY IF EXISTS services_admin_write ON public.government_services;
CREATE POLICY services_admin_write ON public.government_services
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

DROP POLICY IF EXISTS steps_public_read ON public.application_steps;
CREATE POLICY steps_public_read ON public.application_steps
    FOR SELECT TO anon, authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.government_services s
            WHERE s.id = application_steps.service_id AND (s.is_active = true OR public.is_admin_user())
        )
    );

DROP POLICY IF EXISTS steps_admin_write ON public.application_steps;
CREATE POLICY steps_admin_write ON public.application_steps
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

DROP POLICY IF EXISTS faqs_public_read ON public.service_faqs;
CREATE POLICY faqs_public_read ON public.service_faqs
    FOR SELECT TO anon, authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.government_services s
            WHERE s.id = service_faqs.service_id AND (s.is_active = true OR public.is_admin_user())
        )
    );

DROP POLICY IF EXISTS faqs_admin_write ON public.service_faqs;
CREATE POLICY faqs_admin_write ON public.service_faqs
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

DROP POLICY IF EXISTS documents_public_read ON public.documents;
CREATE POLICY documents_public_read ON public.documents
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR public.is_admin_user());

DROP POLICY IF EXISTS documents_admin_write ON public.documents;
CREATE POLICY documents_admin_write ON public.documents
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

DROP POLICY IF EXISTS service_documents_public_read ON public.service_documents;
CREATE POLICY service_documents_public_read ON public.service_documents
    FOR SELECT TO anon, authenticated
    USING (true);

DROP POLICY IF EXISTS service_documents_admin_write ON public.service_documents;
CREATE POLICY service_documents_admin_write ON public.service_documents
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

DROP POLICY IF EXISTS centers_public_read ON public.service_centers;
CREATE POLICY centers_public_read ON public.service_centers
    FOR SELECT TO anon, authenticated
    USING (is_active = true OR public.is_admin_user());

DROP POLICY IF EXISTS centers_admin_write ON public.service_centers;
CREATE POLICY centers_admin_write ON public.service_centers
    FOR ALL TO authenticated
    USING (public.is_admin_user())
    WITH CHECK (public.is_admin_user());

-- 7. Chat conversations & messages (strict owner isolation; guest conversations mediated by FastAPI backend only)
DROP POLICY IF EXISTS chat_conv_owner_all ON public.chat_conversations;
CREATE POLICY chat_conv_owner_all ON public.chat_conversations
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.users u
            WHERE u.id = chat_conversations.user_id
              AND u.supabase_uid = auth.uid()::text
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.users u
            WHERE u.id = chat_conversations.user_id
              AND u.supabase_uid = auth.uid()::text
        )
    );

DROP POLICY IF EXISTS chat_msg_owner_all ON public.chat_messages;
CREATE POLICY chat_msg_owner_all ON public.chat_messages
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1
            FROM public.chat_conversations c
            JOIN public.users u ON u.id = c.user_id
            WHERE c.id = chat_messages.conversation_id
              AND u.supabase_uid = auth.uid()::text
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.chat_conversations c
            JOIN public.users u ON u.id = c.user_id
            WHERE c.id = chat_messages.conversation_id
              AND u.supabase_uid = auth.uid()::text
        )
    );

-- 8. Admin audit logs (read-only for admins; backend DB role inserts)
DROP POLICY IF EXISTS audit_logs_admin_read ON public.admin_audit_logs;
CREATE POLICY audit_logs_admin_read ON public.admin_audit_logs
    FOR SELECT TO authenticated
    USING (public.is_admin_user());

-- Note: refresh_tokens & revoked_access_tokens intentionally have NO anon/authenticated policies (backend-only).

