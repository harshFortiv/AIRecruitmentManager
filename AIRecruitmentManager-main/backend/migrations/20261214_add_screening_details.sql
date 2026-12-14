-- Add explainability and cache metadata while retaining all existing results.
ALTER TABLE public.screening_results
    ADD COLUMN IF NOT EXISTS resume_summary TEXT NOT NULL DEFAULT '';

ALTER TABLE public.screening_results
    ADD COLUMN IF NOT EXISTS education_summary TEXT NOT NULL DEFAULT '';

ALTER TABLE public.screening_results
    ADD COLUMN IF NOT EXISTS score_breakdown TEXT NOT NULL DEFAULT '{}';

ALTER TABLE public.screening_results
    ADD COLUMN IF NOT EXISTS input_fingerprint VARCHAR(64);
