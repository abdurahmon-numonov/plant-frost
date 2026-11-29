# Supabase authentication setup

Plant + Frost uses Supabase Auth for email/password accounts. The app uses the Supabase
publishable/anon key only. Never put a Supabase service-role key in Streamlit secrets or
commit credentials to Git.

## 1. Create a Supabase project

1. Create a project at https://supabase.com/dashboard.
2. Open **Project Settings → API** (or **API Keys**, depending on the dashboard version).
3. Copy the project URL and the publishable key (legacy projects may call this the anon key).

## 2. Configure Streamlit secrets

For local development, create `.streamlit/secrets.toml` (keep this file untracked):

```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
```

For Streamlit Community Cloud, open your app's **Settings → Secrets** and add the same two
values there. Do not commit the real values to GitHub.

## 3. Configure email confirmation

In Supabase, open **Authentication → Providers → Email** and choose whether new users must
confirm their email. With confirmation enabled, users receive an email after sign-up and can
sign in after confirming it.

Add your deployed Plant + Frost URL and local development URL (if used) to the allowed redirect
URLs under **Authentication → URL Configuration**.

## 4. Install and run

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app includes sign-up, sign-in, password-reset email, and sign-out. Supabase handles password
hashing and account verification. The Supabase client is created per Streamlit browser session,
not shared globally between visitors.

## Important before adding private user data

This integration gates the dashboard behind authentication; it does not yet make existing
farm/field records user-specific. Before storing private user data, add Supabase database tables
with Row Level Security (RLS) policies that scope every record to `auth.uid()`.
