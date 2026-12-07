import React, { useEffect, useMemo, useState } from 'react';
import {
  ActivityIndicator, Alert, FlatList, Platform, Pressable, ScrollView, StyleSheet, Switch, Text,
  useWindowDimensions, View,
} from 'react-native';

import { api, Job, SearchForm, SearchResult, Source } from '../api';
import { useAuth } from '../auth';
import { JobCard } from '../components/JobCard';
import { Button, Chip, ChipGroup, Field, Label } from '../components/ui';
import { colors, font, radius } from '../theme';

export const EMPTY_FORM: SearchForm = {
  role: '', location: '', country: 'india', company: '', job_type: '', work_mode: '', experience: '',
  posted_within: '', min_salary: '', salary_only: false, sources: [],
};

const COUNTRIES = [
  { value: 'india', label: 'India' }, { value: 'usa', label: 'USA' }, { value: 'uk', label: 'UK' },
  { value: 'canada', label: 'Canada' }, { value: 'australia', label: 'Australia' },
  { value: 'germany', label: 'Germany' }, { value: 'singapore', label: 'Singapore' }, { value: 'uae', label: 'UAE' },
];
const JOB_TYPES = [
  { value: '', label: 'Any' }, { value: 'fulltime', label: 'Full-time' }, { value: 'parttime', label: 'Part-time' },
  { value: 'contract', label: 'Contract' }, { value: 'internship', label: 'Internship' }, { value: 'temporary', label: 'Temporary' },
];
const WORK_MODES = [
  { value: '', label: 'Any' }, { value: 'remote', label: 'Remote' }, { value: 'hybrid', label: 'Hybrid' }, { value: 'onsite', label: 'On-site' },
];
const EXPERIENCE = [
  { value: '', label: 'Any' }, { value: 'entry', label: 'Entry / Fresher' }, { value: 'mid', label: 'Mid' }, { value: 'senior', label: 'Senior' },
];
const POSTED = [
  { value: '', label: 'Any time' }, { value: '1', label: '24 hours' }, { value: '3', label: '3 days' },
  { value: '7', label: 'Week' }, { value: '30', label: 'Month' },
];
const SORTS = [
  { value: 'relevance', label: 'Best match' }, { value: 'newest', label: 'Newest' }, { value: 'pay', label: 'Highest pay' },
];
const KIND_LABELS: Record<Source['kind'], string> = {
  board: 'Job boards', company: 'Company career sites', 'remote-board': 'Remote job boards',
};

export function SearchScreen({ preset, onNeedLogin }: {
  preset: { form: SearchForm; nonce: number } | null;
  onNeedLogin: () => void;
}) {
  const { width } = useWindowDimensions();
  const wide = width >= 920;
  const { savedIds, toggleSave, token } = useAuth();

  const [form, setForm] = useState<SearchForm>(EMPTY_FORM);
  const [sources, setSources] = useState<Source[]>([]);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [onlySource, setOnlySource] = useState<string | null>(null);
  const [sort, setSort] = useState('relevance');
  const [showFilters, setShowFilters] = useState(true);

  const set = <K extends keyof SearchForm>(k: K, v: SearchForm[K]) => setForm((f) => ({ ...f, [k]: v }));

  useEffect(() => {
    api<{ sources: Source[] }>('/api/sources')
      .then(({ sources: s }) => {
        setSources(s);
        setForm((f) => (f.sources.length ? f : { ...f, sources: s.filter((x) => x.default).map((x) => x.id) }));
      })
      .catch((e) => setError(e.message));
  }, []);

  const search = async (f: SearchForm = form, refresh = false) => {
    if (!f.role.trim() && !f.company.trim()) {
      setError('Enter a role (e.g. "React developer") or a company');
      return;
    }
    setError('');
    setNotice('');
    setOnlySource(null);
    setLoading(true);
    if (!wide) setShowFilters(false);
    try {
      const r = await api<SearchResult>('/api/jobs/search', { body: { ...f, refresh }, token });
      setResult(r);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (preset) {
      const f = { ...EMPTY_FORM, ...preset.form, sources: preset.form.sources?.length ? preset.form.sources : form.sources };
      setForm(f);
      search(f);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [preset?.nonce]);

  const jobs = useMemo(() => {
    let list = [...(result?.jobs ?? [])];
    if (onlySource && result) {
      const label = result.sources[onlySource]?.label;
      list = list.filter((j) => (j.found_in ? j.found_in.includes(onlySource) : j.source === label));
    }
    if (sort === 'newest') list.sort((a, b) => (b.posted_at ?? '').localeCompare(a.posted_at ?? ''));
    if (sort === 'pay') list.sort((a, b) => (b.salary_max ?? b.salary_min ?? 0) - (a.salary_max ?? a.salary_min ?? 0));
    return list;
  }, [result, sort, onlySource]);

  const onSave = async (job: Job) => {
    if (!token) {
      if (Platform.OS === 'web') { if (window.confirm('Log in to save jobs. Go to Account?')) onNeedLogin(); }
      else Alert.alert('Log in to save jobs', '', [{ text: 'Cancel' }, { text: 'Log in', onPress: onNeedLogin }]);
      return;
    }
    toggleSave(job).catch((e) => setError(e.message));
  };

  const toggleSource = (id: string) =>
    set('sources', form.sources.includes(id) ? form.sources.filter((s) => s !== id) : [...form.sources, id]);

  const filters = (
    <View>
      <Field label="Role / keywords" placeholder="e.g. Python developer" value={form.role}
        onChangeText={(v) => set('role', v)} onSubmitEditing={() => search()} returnKeyType="search" />
      <View style={styles.twoCol}>
        <Field half label="Location" placeholder="City, e.g. Bengaluru" value={form.location}
          onChangeText={(v) => set('location', v)} onSubmitEditing={() => search()} />
        <Field half label="Company (optional)" placeholder="e.g. Infosys" value={form.company}
          onChangeText={(v) => set('company', v)} onSubmitEditing={() => search()} />
      </View>
      <ChipGroup label="Country" options={COUNTRIES} value={form.country} onChange={(v) => set('country', v || 'india')} />
      <ChipGroup label="Job type" options={JOB_TYPES} value={form.job_type} onChange={(v) => set('job_type', v)} />
      <ChipGroup label="Work mode" options={WORK_MODES} value={form.work_mode} onChange={(v) => set('work_mode', v)} />
      <ChipGroup label="Experience" options={EXPERIENCE} value={form.experience} onChange={(v) => set('experience', v)} />
      <ChipGroup label="Date posted" options={POSTED} value={form.posted_within} onChange={(v) => set('posted_within', v)} />
      <Field label="Minimum pay (per year)" placeholder="e.g. 600000" keyboardType="numeric" value={form.min_salary}
        onChangeText={(v) => set('min_salary', v.replace(/[^0-9]/g, ''))} />
      <View style={styles.switchRow}>
        <Text style={font.body}>Only jobs that show pay</Text>
        <Switch value={form.salary_only} onValueChange={(v) => set('salary_only', v)}
          trackColor={{ true: colors.accent, false: colors.line }} thumbColor="#fff" />
      </View>

      {(['board', 'company', 'remote-board'] as const).map((kind) => (
        <View key={kind} style={{ marginBottom: 14 }}>
          <Label>{KIND_LABELS[kind]}</Label>
          <View style={styles.wrap}>
            {sources.filter((s) => s.kind === kind).map((s) => (
              <Chip key={s.id} label={s.label} active={form.sources.includes(s.id)} onPress={() => toggleSource(s.id)}
                tone={kind === 'company' ? 'gold' : kind === 'remote-board' ? 'blue' : 'accent'} />
            ))}
          </View>
        </View>
      ))}
      <Button title={loading ? 'Searching…' : 'Search jobs'} onPress={() => search()} disabled={loading} />
      <Pressable onPress={() => setForm({ ...EMPTY_FORM, sources: form.sources })} style={{ marginTop: 10, alignSelf: 'center' }}>
        <Text style={[font.small, { textDecorationLine: 'underline' }]}>Clear filters</Text>
      </Pressable>
    </View>
  );

  const summary = result && (
    <View style={{ marginBottom: 12 }}>
      <View style={styles.summaryRow}>
        <Text style={font.h2}>
          {onlySource ? `${jobs.length} of ${result.count} openings · ${result.sources[onlySource]?.label}` : `${result.count} openings`}
        </Text>
        <Text style={font.small}>
          {result.cached ? 'from cache' : `${(result.took_ms / 1000).toFixed(1)}s`}
          {'  ·  '}
        </Text>
        <Pressable onPress={() => search(form, true)}><Text style={[font.small, styles.link]}>refresh</Text></Pressable>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6, paddingVertical: 8 }}>
        <Pressable onPress={() => setOnlySource(null)} accessibilityRole="button"
          accessibilityState={{ selected: !onlySource }}
          style={[styles.status, { backgroundColor: onlySource ? colors.accentSoft : colors.accent }]}>
          <Text style={{ fontSize: 12, fontWeight: '600', color: onlySource ? colors.accent : '#fff' }}>All {result.count}</Text>
        </Pressable>
        {Object.entries(result.sources).map(([id, s]) => {
          const active = onlySource === id;
          const tone = active ? [colors.accent, '#fff'] : s.ok ? [colors.accentSoft, colors.accent]
            : s.setup || s.blocked ? ['#ECEAE4', colors.muted] : [colors.warnSoft, colors.warn];
          return (
            <Pressable key={id} accessibilityRole="button" accessibilityState={{ selected: active }}
              onPress={() => {
                if (!s.ok) setNotice(`${s.label}: ${s.error}`);
                else setOnlySource(active ? null : id);
              }}
              style={({ hovered }: any) => [styles.status, { backgroundColor: tone[0] }, hovered && s.ok && !active && { borderColor: colors.accent }]}>
              <Text style={{ fontSize: 12, fontWeight: '600', color: tone[1] }}>
                {s.label} {s.ok ? s.kept : s.setup ? '· needs setup' : s.blocked ? '· blocked' : '✕'}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>
      <View style={styles.wrap}>
        {SORTS.map((o) => <Chip key={o.value} label={o.label} active={sort === o.value} onPress={() => setSort(o.value)} />)}
      </View>
    </View>
  );

  const resultsHeader = (
    <View>
      {!wide && (
        <View style={{ marginBottom: 8 }}>
          <Pressable onPress={() => setShowFilters((s) => !s)} style={styles.toggle}>
            <Text style={font.h2}>{showFilters ? 'Hide filters' : 'Search & filters'}</Text>
            <Text style={font.small}>
              {!showFilters && form.role ? `${form.role}${form.location ? ' · ' + form.location : ''}` : ''}
            </Text>
          </Pressable>
          {showFilters && <View style={styles.panel}>{filters}</View>}
        </View>
      )}
      {!!error && <Text style={styles.error}>{error}</Text>}
      {!!notice && (
        <Pressable onPress={() => setNotice('')} style={styles.notice}>
          <Text style={{ color: colors.ink, flex: 1 }}>{notice}</Text>
          <Text style={font.small}>✕</Text>
        </Pressable>
      )}
      {loading && (
        <View style={styles.loading}>
          <ActivityIndicator color={colors.accent} />
          <Text style={[font.small, { marginTop: 8 }]}>Checking job boards and company career sites…</Text>
        </View>
      )}
      {!loading && summary}
    </View>
  );

  const empty = !loading && (
    <View style={styles.emptyBox}>
      <Text style={[font.h2, { textAlign: 'center' }]}>
        {result ? 'No openings matched' : 'Find openings across boards and company sites'}
      </Text>
      <Text style={[font.small, { textAlign: 'center', marginTop: 6 }]}>
        {result ? 'Try fewer filters, a broader role, or more sources.' : 'Indeed, LinkedIn, Glassdoor, Accenture, NVIDIA, Salesforce and more, in one search.'}
      </Text>
    </View>
  );

  const list = (
    <FlatList
      data={loading ? [] : jobs}
      keyExtractor={(j) => j.id}
      renderItem={({ item }) => <JobCard job={item} saved={savedIds.has(item.id)} onToggleSave={() => onSave(item)} />}
      ListHeaderComponent={resultsHeader}
      ListEmptyComponent={empty || undefined}
      contentContainerStyle={{ padding: 16, paddingBottom: 40 }}
      keyboardShouldPersistTaps="handled"
    />
  );

  if (!wide) return list;
  return (
    <View style={{ flex: 1, flexDirection: 'row' }}>
      <ScrollView style={styles.sidebar} contentContainerStyle={{ padding: 20 }} keyboardShouldPersistTaps="handled">
        {filters}
      </ScrollView>
      <View style={{ flex: 1, maxWidth: 860 }}>{list}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  twoCol: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 12 },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  switchRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 },
  sidebar: { width: 380, maxWidth: 380, borderRightWidth: 1, borderRightColor: colors.line, backgroundColor: '#FBFAF7' },
  panel: { backgroundColor: '#FBFAF7', borderRadius: radius.lg, borderWidth: 1, borderColor: colors.line, padding: 16, marginTop: 8 },
  toggle: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6 },
  summaryRow: { flexDirection: 'row', alignItems: 'baseline', gap: 10 },
  link: { color: colors.accent, textDecorationLine: 'underline' },
  status: { paddingHorizontal: 10, paddingVertical: 5, borderRadius: 999, borderWidth: 1, borderColor: 'transparent' },
  error: { color: colors.warn, backgroundColor: colors.warnSoft, padding: 12, borderRadius: radius.md, marginBottom: 12 },
  notice: { flexDirection: 'row', gap: 10, backgroundColor: colors.goldSoft, padding: 12, borderRadius: radius.md, marginBottom: 12 },
  loading: { alignItems: 'center', paddingVertical: 40 },
  emptyBox: { paddingVertical: 60, paddingHorizontal: 20 },
});
