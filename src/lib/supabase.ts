import { createClient, SupabaseClient } from '@supabase/supabase-js';
let instance: SupabaseClient | undefined;
export function getSupabase(): SupabaseClient {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) throw new Error('Authentication unavailable: Supabase is not configured.');
  instance ??= createClient(url, key);
  return instance;
}
