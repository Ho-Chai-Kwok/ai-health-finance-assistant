import { useEffect, useState } from 'react'
import { createClient } from '@supabase/supabase-js'

// Supabase Auth (email + password). The publishable key is meant to be
// public; it can't read the meal log table (RLS) — the backend does that
// after checking the signed-in user's token.
const url = process.env.EXPO_PUBLIC_SUPABASE_URL
const key = process.env.EXPO_PUBLIC_SUPABASE_KEY

export const supabase = url && key ? createClient(url, key) : null

// Authorization header for backend calls ({} when signed out).
export async function authHeader() {
  if (!supabase) return {}
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}

// The current user (or null), kept up to date on sign in / out.
export function useUser() {
  const [user, setUser] = useState(null)
  useEffect(() => {
    if (!supabase) return
    supabase.auth.getSession().then(({ data }) => setUser(data.session?.user ?? null))
    const { data } = supabase.auth.onAuthStateChange((_e, session) => setUser(session?.user ?? null))
    return () => data.subscription.unsubscribe()
  }, [])
  return user
}
