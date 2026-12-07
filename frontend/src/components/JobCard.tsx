import React, { useState } from 'react';
import { Image, Linking, Platform, Pressable, StyleSheet, Text, View } from 'react-native';

import { Job } from '../api';
import { colors, radius } from '../theme';
import { Pill } from './ui';

const SYMBOLS: Record<string, string> = { INR: '₹', USD: '$', GBP: '£', EUR: '€' };

function compact(n: number, currency: string) {
  if (currency === 'INR' && n >= 100000) return `${+(n / 100000).toFixed(1)}L`;
  if (n >= 1_000_000) return `${+(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1000) return `${Math.round(n / 1000)}K`;
  return `${Math.round(n)}`;
}

export function salaryLabel(j: Job) {
  if (j.salary_min || j.salary_max) {
    const s = SYMBOLS[j.currency] ?? (j.currency ? `${j.currency} ` : '');
    const lo = j.salary_min ?? j.salary_max!;
    const hi = j.salary_max ?? j.salary_min!;
    return lo === hi ? `${s}${compact(lo, j.currency)}/yr` : `${s}${compact(lo, j.currency)}–${compact(hi, j.currency)}/yr`;
  }
  return j.salary_text;
}

function postedLabel(j: Job) {
  if (j.posted_text) return j.posted_text.replace(/^Posted /, '');
  if (!j.posted_at) return '';
  const days = Math.floor((Date.now() - new Date(j.posted_at).getTime()) / 86400000);
  return days <= 0 ? 'Today' : days === 1 ? 'Yesterday' : `${days}d ago`;
}

export function JobCard({ job, saved, onToggleSave }: { job: Job; saved: boolean; onToggleSave: () => void }) {
  const [logoFailed, setLogoFailed] = useState(false);
  const salary = salaryLabel(job);
  const posted = postedLabel(job);
  const sourceTone =
    job.source_type === 'company'
      ? { bg: colors.goldSoft, color: colors.gold, text: `${job.source} careers` }
      : job.source_type === 'remote-board'
        ? { bg: colors.blueSoft, color: colors.blue, text: job.source }
        : { bg: '#EEECE6', color: colors.ink, text: job.source };

  const open = () => {
    if (Platform.OS === 'web') window.open(job.url, '_blank', 'noopener');
    else Linking.openURL(job.url);
  };

  return (
    <Pressable onPress={open} style={({ pressed, hovered }: any) => [styles.card, (hovered || pressed) && styles.cardHover]}>
      <View style={styles.row}>
        {job.logo && !logoFailed ? (
          <Image source={{ uri: job.logo }} style={styles.logo} onError={() => setLogoFailed(true)} />
        ) : (
          <View style={[styles.logo, styles.initials]}>
            <Text style={{ fontWeight: '800', color: colors.accent, fontSize: 16 }}>
              {(job.company || job.title).trim().charAt(0).toUpperCase()}
            </Text>
          </View>
        )}
        <View style={{ flex: 1 }}>
          <Text style={styles.title} numberOfLines={2}>{job.title}</Text>
          <Text style={styles.company} numberOfLines={1}>
            {job.company}{job.location ? `  ·  ${job.location}` : ''}
          </Text>
        </View>
        <Pressable
          onPress={(e) => { e.stopPropagation?.(); onToggleSave(); }}
          hitSlop={10}
          accessibilityLabel={saved ? 'Remove from saved' : 'Save job'}
          style={styles.save}
        >
          <Text style={{ fontSize: 20, color: saved ? colors.accent : '#B9B6AE' }}>{saved ? '★' : '☆'}</Text>
        </Pressable>
      </View>

      {!!job.description && <Text style={styles.desc} numberOfLines={2}>{job.description}</Text>}

      <View style={styles.pills}>
        <Pill text={sourceTone.text} bg={sourceTone.bg} color={sourceTone.color} />
        {!!salary && <Pill text={salary} bg={colors.accentSoft} color={colors.accent} />}
        {job.remote && <Pill text="Remote" bg={colors.blueSoft} color={colors.blue} />}
        {!!job.job_type && <Pill text={job.job_type} bg="#EEECE6" color={colors.muted} />}
        {!!posted && <Text style={styles.posted}>{posted}</Text>}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.line,
    padding: 16,
    marginBottom: 12,
  },
  cardHover: { borderColor: colors.accent },
  row: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  logo: { width: 42, height: 42, borderRadius: 10, backgroundColor: '#F0EEE8' },
  initials: { alignItems: 'center', justifyContent: 'center', backgroundColor: colors.accentSoft },
  title: { fontSize: 16, fontWeight: '700', color: colors.ink, lineHeight: 21 },
  company: { fontSize: 13, color: colors.muted, marginTop: 3 },
  save: { paddingHorizontal: 4 },
  desc: { fontSize: 13, color: '#4A4E55', marginTop: 10, lineHeight: 19 },
  pills: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 12, alignItems: 'center' },
  posted: { fontSize: 12, color: colors.muted, marginLeft: 'auto' },
});
