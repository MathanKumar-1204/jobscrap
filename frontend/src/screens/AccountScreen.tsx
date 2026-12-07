import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { api, SearchForm } from '../api';
import { useAuth } from '../auth';
import { Button, Chip, Field } from '../components/ui';
import { colors, font, radius } from '../theme';

type HistoryItem = { params: Partial<SearchForm> & { posted_within?: number; min_salary?: number }; count: number; created_at: string };

export function AccountScreen({ onRunSearch }: { onRunSearch: (f: Partial<SearchForm>) => void }) {
  const { user, token, login, signup, logout } = useAuth();
  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [history, setHistory] = useState<HistoryItem[]>([]);

  useEffect(() => {
    if (token) api<{ searches: HistoryItem[] }>('/api/history', { token }).then((r) => setHistory(r.searches)).catch(() => {});
  }, [token]);

  const submit = async () => {
    setBusy(true);
    setError('');
    try {
      if (mode === 'login') await login(email.trim(), password);
      else await signup(name.trim(), email.trim(), password);
      setPassword('');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
      {user ? (
        <View>
          <View style={styles.card}>
            <Text style={font.h2}>{user.name || 'Your account'}</Text>
            <Text style={[font.small, { marginTop: 4, marginBottom: 16 }]}>{user.email}</Text>
            <Button title="Log out" variant="ghost" onPress={logout} />
          </View>
          <Text style={[font.h2, { marginTop: 24, marginBottom: 10 }]}>Recent searches</Text>
          {history.length === 0 && <Text style={font.small}>Your searches will show up here.</Text>}
          {history.map((h, i) => {
            const p = h.params;
            return (
              <Pressable
                key={i}
                style={({ pressed }) => [styles.history, pressed && { opacity: 0.7 }]}
                onPress={() =>
                  onRunSearch({
                    ...p,
                    posted_within: p.posted_within ? String(p.posted_within) : '',
                    min_salary: p.min_salary ? String(p.min_salary) : '',
                  } as Partial<SearchForm>)
                }
              >
                <Text style={{ fontWeight: '700', color: colors.ink }}>
                  {[p.role, p.company].filter(Boolean).join(' at ') || 'Search'}
                  {p.location ? ` · ${p.location}` : ''}
                </Text>
                <Text style={font.small}>
                  {h.count} results · {new Date(h.created_at + 'Z').toLocaleString()}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ) : (
        <View style={styles.card}>
          <View style={{ flexDirection: 'row', gap: 8, marginBottom: 18 }}>
            <Chip label="Log in" active={mode === 'login'} onPress={() => setMode('login')} />
            <Chip label="Sign up" active={mode === 'signup'} onPress={() => setMode('signup')} />
          </View>
          {mode === 'signup' && <Field label="Name" value={name} onChangeText={setName} autoComplete="name" />}
          <Field label="Email" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address"
            autoComplete="email" />
          <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'} onSubmitEditing={submit} />
          {!!error && <Text style={{ color: colors.warn, marginBottom: 12 }}>{error}</Text>}
          <Button title={busy ? 'Please wait…' : mode === 'login' ? 'Log in' : 'Create account'} onPress={submit} disabled={busy} />
          <Text style={[font.small, { marginTop: 14 }]}>
            An account lets you save jobs and keeps your search history on every device.
          </Text>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: 16, maxWidth: 560, width: '100%', alignSelf: 'center' },
  card: { backgroundColor: colors.surface, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.line, padding: 20 },
  history: { backgroundColor: colors.surface, borderRadius: radius.md, borderWidth: 1, borderColor: colors.line, padding: 14, marginBottom: 8, gap: 4 },
});
