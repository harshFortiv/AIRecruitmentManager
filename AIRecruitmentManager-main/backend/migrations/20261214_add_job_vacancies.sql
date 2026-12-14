-- Add vacancy count without changing existing job records.
ALTER TABLE public.jobs
    ADD COLUMN IF NOT EXISTS vacancies INTEGER NOT NULL DEFAULT 1;
