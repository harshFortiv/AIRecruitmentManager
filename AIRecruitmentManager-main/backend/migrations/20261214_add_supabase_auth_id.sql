-- Link existing Fortiv user profiles to Supabase Auth identities.
-- Nullable to preserve existing profiles until the migration script links each account.
ALTER TABLE users ADD COLUMN IF NOT EXISTS supabase_auth_id VARCHAR(36);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_supabase_auth_id ON users (supabase_auth_id);
