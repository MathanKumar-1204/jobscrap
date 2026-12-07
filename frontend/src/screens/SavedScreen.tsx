import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, FlatList, Text, View } from 'react-native';

import { Job } from '../api';
import { useAuth } from '../auth';
import { JobCard } from '../components/JobCard';
import { Button } from '../components/ui';
import { colors, font } from '../theme';

export function SavedScreen({ onNeedLogin }: { onNeedLogin: () => void }) {
  const { token, refreshSaved, savedIds, toggleSave } = useAuth();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    if (!token) return;
    setLoading(true);
    refreshSaved().then(setJobs).catch((e) => setError(e.message)).finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(load, [load]);

  if (!token) {
    return (
      <View style={{ padding: 32, alignItems: 'center' }}>
        <Text style={[font.h2, { marginBottom: 6 }]}>Save jobs to apply later</Text>
        <Text style={[font.small, { marginBottom: 18, textAlign: 'center' }]}>
          Log in and tap the star on any opening. Saved jobs sync between the website and the app.
        </Text>
        <Button title="Log in or sign up" onPress={onNeedLogin} />
      </View>
    );
  }

  return (
    <FlatList
      data={jobs}
      keyExtractor={(j) => j.id}
      contentContainerStyle={{ padding: 16, maxWidth: 860, width: '100%', alignSelf: 'center' }}
      onRefresh={load}
      refreshing={loading}
      ListHeaderComponent={
        <View style={{ marginBottom: 12 }}>
          <Text style={font.h2}>{jobs.length} saved</Text>
          {!!error && <Text style={{ color: colors.warn, marginTop: 6 }}>{error}</Text>}
        </View>
      }
      ListEmptyComponent={
        loading ? <ActivityIndicator color={colors.accent} /> : <Text style={font.small}>Nothing saved yet.</Text>
      }
      renderItem={({ item }) => (
        <JobCard
          job={item}
          saved={savedIds.has(item.id)}
          onToggleSave={() =>
            toggleSave(item)
              .then(() => setJobs((js) => js.filter((j) => j.id !== item.id || !savedIds.has(item.id))))
              .catch((e) => setError(e.message))
          }
        />
      )}
    />
  );
}
