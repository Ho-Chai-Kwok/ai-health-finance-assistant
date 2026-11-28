import { createElement } from 'react'
import { View, Text, TextInput, TouchableOpacity, StyleSheet, Platform } from 'react-native'

// How much was eaten, in grams. Nutrition data is per 100 g, so callers
// scale by grams / 100 and log quantity = grams / 100.
const PRESETS = [50, 100, 200, 300]
const SLIDER_MAX = 1000 // typing allows up to 5000 g

export function parseGrams(text) {
  const g = parseFloat(String(text).replace(',', '.'))
  return Number.isFinite(g) && g > 0 ? Math.min(g, 5000) : 0
}

export default function GramsInput({ value, onChange }) {
  return (
    <View style={styles.wrap}>
      <View style={styles.row}>
        <Text style={styles.label}>Amount eaten</Text>
        <View style={styles.inputBox}>
          <TextInput
            style={styles.input}
            value={value}
            onChangeText={t => onChange(t.replace(/[^0-9.,]/g, ''))}
            keyboardType="decimal-pad"
            accessibilityLabel="Amount eaten in grams"
            maxLength={6}
          />
          <Text style={styles.unit}>g</Text>
        </View>
      </View>
      {Platform.OS === 'web' && createElement('input', {
        type: 'range', min: 0, max: SLIDER_MAX, step: 5,
        value: Math.min(parseGrams(value), SLIDER_MAX),
        onChange: e => onChange(String(e.target.value)),
        'aria-label': 'Portion size in grams',
        style: { width: '100%', marginTop: 10, accentColor: '#007AFF' },
      })}
      <View style={styles.presets}>
        {PRESETS.map(g => (
          <TouchableOpacity
            key={g}
            style={[styles.preset, String(g) === value && styles.presetOn]}
            onPress={() => onChange(String(g))}
          >
            <Text style={[styles.presetText, String(g) === value && styles.presetTextOn]}>{g} g</Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  wrap:         { marginTop: 10 },
  row:          { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  label:        { fontSize: 14, color: '#1C1C1E', fontWeight: '600' },
  inputBox:     { flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderColor: '#E5E5EA', borderRadius: 8, paddingHorizontal: 10 },
  input:        { width: 70, paddingVertical: 8, fontSize: 16, textAlign: 'right' },
  unit:         { fontSize: 15, color: '#8E8E93', marginLeft: 4 },
  presets:      { flexDirection: 'row', gap: 8, marginTop: 8 },
  preset:       { paddingVertical: 6, paddingHorizontal: 12, borderRadius: 14, backgroundColor: '#F2F2F7' },
  presetOn:     { backgroundColor: '#007AFF' },
  presetText:   { fontSize: 13, color: '#1C1C1E' },
  presetTextOn: { color: '#fff', fontWeight: '600' },
})
