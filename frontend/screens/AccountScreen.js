import { useState } from 'react'
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator } from 'react-native'
import { supabase, useUser } from '../services/supabase'

// Deliberately simple: email + password, with sign up, sign in and sign
// out. Supabase Auth stores the session in the browser; the backend only
// ever sees a signed token, never the password.
export default function AccountScreen() {
  const user = useUser()
  const [email, setEmail]       = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy]         = useState(false)
  const [message, setMessage]   = useState(null)

  if (!supabase) {
    return <View style={styles.container}><Text style={styles.note}>Accounts aren't configured in this build.</Text></View>
  }

  const run = async (action) => {
    setBusy(true); setMessage(null)
    try {
      const creds = { email: email.trim(), password }
      const { data, error } = action === 'signup'
        ? await supabase.auth.signUp(creds)
        : await supabase.auth.signInWithPassword(creds)
      if (error) setMessage({ ok: false, text: error.message })
      else if (action === 'signup' && !data.session) setMessage({ ok: true, text: 'Check your email to confirm your account, then sign in.' })
      else { setPassword(''); setMessage(null) }
    } finally { setBusy(false) }
  }

  const signOut = async () => {
    await supabase.auth.signOut()
    setEmail(''); setPassword(''); setMessage(null)
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Account 👤</Text>
        <Text style={styles.subtitle}>Your meal log, saved to your account</Text>
      </View>

      <View style={styles.card}>
        {user ? (
          <>
            <Text style={styles.label}>Signed in as</Text>
            <Text style={styles.email}>{user.email}</Text>
            <TouchableOpacity style={[styles.btn, styles.btnOutline]} onPress={signOut}>
              <Text style={styles.btnOutlineText}>Sign out</Text>
            </TouchableOpacity>
          </>
        ) : (
          <>
            <TextInput style={styles.input} placeholder="Email" value={email} onChangeText={setEmail}
              autoCapitalize="none" keyboardType="email-address" autoComplete="email" />
            <TextInput style={styles.input} placeholder="Password (6+ characters)" value={password}
              onChangeText={setPassword} secureTextEntry autoComplete="password" />
            {message && <Text style={[styles.message, { color: message.ok ? '#34C759' : '#FF3B30' }]}>{message.text}</Text>}
            {busy ? <ActivityIndicator style={{ marginTop: 12 }} /> : (
              <>
                <TouchableOpacity style={styles.btn} onPress={() => run('signin')} disabled={!email || !password}>
                  <Text style={styles.btnText}>Sign in</Text>
                </TouchableOpacity>
                <TouchableOpacity style={[styles.btn, styles.btnOutline]} onPress={() => run('signup')} disabled={!email || !password}>
                  <Text style={styles.btnOutlineText}>Create account</Text>
                </TouchableOpacity>
              </>
            )}
          </>
        )}
      </View>
      <Text style={styles.note}>Food search, scanning, chat and trading work without an account.</Text>
    </View>
  )
}

const styles = StyleSheet.create({
  container:      { flex: 1, backgroundColor: '#F2F2F7' },
  header:         { backgroundColor: '#5856D6', padding: 24, paddingTop: 48 },
  title:          { fontSize: 26, fontWeight: '700', color: '#fff' },
  subtitle:       { fontSize: 13, color: 'rgba(255,255,255,0.85)', marginTop: 4 },
  card:           { backgroundColor: '#fff', margin: 16, borderRadius: 14, padding: 16 },
  input:          { borderWidth: 1, borderColor: '#E5E5EA', borderRadius: 10, padding: 12, fontSize: 15, marginBottom: 10 },
  btn:            { backgroundColor: '#5856D6', borderRadius: 10, padding: 13, alignItems: 'center', marginTop: 8 },
  btnText:        { color: '#fff', fontWeight: '700', fontSize: 15 },
  btnOutline:     { backgroundColor: '#fff', borderWidth: 1.5, borderColor: '#5856D6' },
  btnOutlineText: { color: '#5856D6', fontWeight: '700', fontSize: 15 },
  label:          { fontSize: 13, color: '#8E8E93' },
  email:          { fontSize: 17, fontWeight: '600', color: '#1C1C1E', marginTop: 4, marginBottom: 8 },
  message:        { fontSize: 13, marginTop: 2, marginBottom: 4 },
  note:           { fontSize: 12, color: '#8E8E93', textAlign: 'center', marginHorizontal: 24 },
})
