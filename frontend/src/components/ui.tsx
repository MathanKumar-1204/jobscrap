import React from 'react';
import { Pressable, StyleSheet, Text, TextInput, TextInputProps, View, ViewStyle } from 'react-native';

import { colors, font, radius } from '../theme';

export function Label({ children }: { children: React.ReactNode }) {
  return <Text style={[font.label, { marginBottom: 6 }]}>{children}</Text>;
}

export function Field({ label, style, half, ...props }: TextInputProps & { label: string; half?: boolean }) {
  return (
    <View style={[{ marginBottom: 14 }, half && { flexGrow: 1, flexBasis: 160 }]}>
      <Label>{label}</Label>
      <TextInput placeholderTextColor="#A3A6AB" style={[styles.input, style]} {...props} />
    </View>
  );
}

export function Chip({ label, active, onPress, tone = 'accent' }: {
  label: string; active?: boolean; onPress?: () => void; tone?: 'accent' | 'gold' | 'blue';
}) {
  const bg = { accent: colors.accent, gold: colors.gold, blue: colors.blue }[tone];
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: !!active }}
      style={({ pressed }) => [
        styles.chip,
        active && { backgroundColor: bg, borderColor: bg },
        pressed && { opacity: 0.75 },
      ]}
    >
      <Text style={[styles.chipText, active && { color: '#fff' }]}>{label}</Text>
    </Pressable>
  );
}

export type Option = { value: string; label: string };

export function ChipGroup({ label, options, value, onChange }: {
  label: string; options: Option[]; value: string; onChange: (v: string) => void;
}) {
  return (
    <View style={{ marginBottom: 14 }}>
      <Label>{label}</Label>
      <View style={styles.wrap}>
        {options.map((o) => (
          <Chip key={o.value} label={o.label} active={value === o.value}
            onPress={() => onChange(value === o.value && o.value !== '' ? '' : o.value)} />
        ))}
      </View>
    </View>
  );
}

export function Button({ title, onPress, variant = 'primary', disabled, style }: {
  title: string; onPress: () => void; variant?: 'primary' | 'ghost'; disabled?: boolean; style?: ViewStyle;
}) {
  const primary = variant === 'primary';
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      style={({ pressed }) => [
        styles.button,
        primary ? { backgroundColor: colors.ink } : { borderWidth: 1, borderColor: colors.line, backgroundColor: colors.surface },
        (pressed || disabled) && { opacity: 0.6 },
        style,
      ]}
    >
      <Text style={{ color: primary ? '#fff' : colors.ink, fontWeight: '700', fontSize: 15 }}>{title}</Text>
    </Pressable>
  );
}

export function Pill({ text, bg, color }: { text: string; bg: string; color: string }) {
  return (
    <View style={[styles.pill, { backgroundColor: bg }]}>
      <Text style={{ color, fontSize: 11.5, fontWeight: '600' }} numberOfLines={1}>{text}</Text>
    </View>
  );
}

export const styles = StyleSheet.create({
  input: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.line,
    borderRadius: radius.md,
    paddingHorizontal: 14,
    paddingVertical: 11,
    fontSize: 15,
    color: colors.ink,
  },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.line,
    backgroundColor: colors.surface,
  },
  chipText: { fontSize: 13, fontWeight: '600', color: colors.ink },
  button: { paddingVertical: 13, paddingHorizontal: 18, borderRadius: radius.md, alignItems: 'center', justifyContent: 'center' },
  pill: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 6, maxWidth: 220 },
});
