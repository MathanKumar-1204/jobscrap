import { StatusBar } from 'expo-status-bar';
import React, { useState } from 'react';
import { Platform, Pressable, SafeAreaView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';

import { SearchForm } from './src/api';
import { AuthProvider, useAuth } from './src/auth';
import { AccountScreen } from './src/screens/AccountScreen';
import { SavedScreen } from './src/screens/SavedScreen';
import { EMPTY_FORM, SearchScreen } from './src/screens/SearchScreen';
import { colors } from './src/theme';

type Tab = 'search' | 'saved' | 'account';
const TABS: { id: Tab; label: string; icon: string }[] = [
  { id: 'search', label: 'Search', icon: '⌕' },
  { id: 'saved', label: 'Saved', icon: '★' },
  { id: 'account', label: 'Account', icon: '◉' },
];

function Shell() {
  const [tab, setTab] = useState<Tab>('search');
  const [preset, setPreset] = useState<{ form: SearchForm; nonce: number } | null>(null);
  const { savedIds } = useAuth();
  const { width } = useWindowDimensions();
  const topNav = Platform.OS === 'web' && width >= 720;

  const runSearch = (f: Partial<SearchForm>) => {
    setPreset({ form: { ...EMPTY_FORM, ...f }, nonce: Date.now() });
    setTab('search');
  };
  const goAccount = () => setTab('account');

  const tabButtons = TABS.map((t) => {
    const active = tab === t.id;
    const badge = t.id === 'saved' && savedIds.size ? ` ${savedIds.size}` : '';
    return (
      <Pressable key={t.id} onPress={() => setTab(t.id)} accessibilityRole="tab" accessibilityState={{ selected: active }}
        style={topNav ? [styles.topTab, active && styles.topTabActive] : styles.bottomTab}>
        {!topNav && <Text style={[styles.icon, active && { color: colors.accent }]}>{t.icon}</Text>}
        <Text style={[topNav ? styles.topTabText : styles.bottomTabText, active && { color: topNav ? colors.ink : colors.accent }]}>
          {t.label}{badge}
        </Text>
      </Pressable>
    );
  });

  return (
    <SafeAreaView style={styles.root}>
      <StatusBar style="dark" />
      <View style={styles.header}>
        <Text style={styles.brand}>job<Text style={{ color: colors.accent }}>scout</Text></Text>
        {topNav ? <View style={{ flexDirection: 'row', gap: 4 }}>{tabButtons}</View>
          : <Text style={styles.tagline}>every opening, one search</Text>}
      </View>
      <View style={{ flex: 1 }}>
        {/* Search stays mounted so results survive tab switches */}
        <View style={{ flex: 1, display: tab === 'search' ? 'flex' : 'none' }}>
          <SearchScreen preset={preset} onNeedLogin={goAccount} />
        </View>
        {tab === 'saved' && <SavedScreen onNeedLogin={goAccount} />}
        {tab === 'account' && <AccountScreen onRunSearch={runSearch} />}
      </View>
      {!topNav && <View style={styles.bottomBar}>{tabButtons}</View>}
    </SafeAreaView>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg, paddingTop: Platform.OS === 'android' ? 32 : 0 },
  header: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between',
    paddingHorizontal: 20, paddingVertical: 14, borderBottomWidth: 1, borderBottomColor: colors.line, backgroundColor: colors.bg,
  },
  brand: { fontSize: 22, fontWeight: '900', color: colors.ink, letterSpacing: -0.8 },
  tagline: { fontSize: 12, color: colors.muted },
  topTab: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 999 },
  topTabActive: { backgroundColor: '#E9E6DE' },
  topTabText: { fontSize: 14, fontWeight: '600', color: colors.muted },
  bottomBar: { flexDirection: 'row', borderTopWidth: 1, borderTopColor: colors.line, backgroundColor: colors.surface, paddingBottom: Platform.OS === 'ios' ? 0 : 6 },
  bottomTab: { flex: 1, alignItems: 'center', paddingVertical: 8 },
  bottomTabText: { fontSize: 11, fontWeight: '600', color: colors.muted, marginTop: 2 },
  icon: { fontSize: 18, color: colors.muted },
});
