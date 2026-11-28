import { useState } from 'react'
import {
  View, Text, StyleSheet, TouchableOpacity,
  Image, ScrollView, ActivityIndicator, Alert
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { foodApi } from '../services/foodApi'
import { COLORS } from '../constants/colors'

export default function ScanScreen() {
  const [photo, setPhoto]     = useState(null)
  const [result, setResult]   = useState(null)
  const [loading, setLoading] = useState(false)
  const [mode, setMode]       = useState('upload') // 'upload' | 'result'

  const pickImage = () => {
    // Web file input
    const input = document.createElement('input')
    input.type   = 'file'
    input.accept = 'image/*'
    input.capture = 'environment' // opens camera on mobile browsers
    input.onchange = async (e) => {
      const file = e.target.files[0]
      if (!file) return
      const url = URL.createObjectURL(file)
      setPhoto({ uri: url, file })
    }
    input.click()
  }

  const analysePhoto = async () => {
  if (!photo?.file) return
  setLoading(true)
  try {
    const data = await foodApi.analyseImage(photo.file)
    console.log('API response:', JSON.stringify(data))
    if (data.error) {
      alert(`API Error: ${data.error}`)
      return
    }
    setResult(data)
    setMode('result')
  } catch (e) {
    console.log('Full error:', e)
    alert(`Error: ${e.message}`)
  } finally {
    setLoading(false)
  }
}

  const logMeal = async () => {
    if (!result?.top_food) return
    try {
      const res = await foodApi.logMeal('scanned meal', [{ name: result.top_food, quantity: 1 }])
      if (res.error) { alert(res.error); return }
      alert(`✅ ${result.top_food} logged!`)
    } catch {
      alert('Could not log meal')
    }
  }

  const reset = () => {
    setMode('upload')
    setPhoto(null)
    setResult(null)
  }

  const getCategoryColor = (cat) => ({
    high_protein:      '#E8F5E9',
    high_carbohydrate: '#E3F2FD',
    high_fat:          '#FFF8E1',
    high_sugar:        '#FCE4EC',
    low_calorie:       '#F3E5F5',
    high_fiber:        '#E0F2F1',
    balanced:          '#F5F5F5'
  }[cat] || '#F5F5F5')

  // Upload mode
  if (mode === 'upload') {
    return (
      <View style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.title}>Food Scanner</Text>
          <Text style={styles.subtitle}>Upload a photo to identify food</Text>
        </View>

        <View style={styles.uploadArea}>
          {photo ? (
            <Image source={{ uri: photo.uri }} style={styles.preview} />
          ) : (
            <View style={styles.placeholder}>
              <Ionicons name="camera" size={64} color={COLORS.secondary} />
              <Text style={styles.placeholderText}>
                Tap to select a food photo
              </Text>
              <Text style={styles.placeholderSub}>
                On mobile: opens camera directly
              </Text>
            </View>
          )}
        </View>

        <View style={styles.btnRow}>
          <TouchableOpacity style={styles.uploadBtn} onPress={pickImage}>
            <Ionicons name="images" size={20} color="#fff" />
            <Text style={styles.uploadBtnText}>
              {photo ? 'Change Photo' : 'Select Photo'}
            </Text>
          </TouchableOpacity>

          {photo && (
            <TouchableOpacity
              style={styles.analyseBtn}
              onPress={analysePhoto}
              disabled={loading}
            >
              {loading
                ? <ActivityIndicator color="#fff" />
                : <>
                    <Ionicons name="scan" size={20} color="#fff" />
                    <Text style={styles.analyseBtnText}>Analyse</Text>
                  </>
              }
            </TouchableOpacity>
          )}
        </View>
      </View>
    )
  }

  // Result mode
  return (
    <ScrollView style={styles.resultContainer}>
      <Image source={{ uri: photo.uri }} style={styles.resultImage} />

      {/* Prediction */}
      <View style={styles.card}>
        <Text style={styles.foodName}>{result?.top_food}</Text>
        <Text style={styles.confidence}>
          {((result?.predictions?.[0]?.confidence || 0) * 100).toFixed(0)}% confidence
        </Text>
        <View style={[styles.categoryBadge,
          { backgroundColor: getCategoryColor(result?.category) }]}>
          <Text style={styles.categoryText}>
            {result?.category?.replace(/_/g, ' ')}
          </Text>
        </View>
      </View>

      {/* Nutrition grid */}
      {result?.nutrition && (
        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Nutrition</Text>
          <View style={styles.macroGrid}>
            {[
              { label: 'Calories', value: result.nutrition.calories, unit: 'kcal', color: '#FF6B6B' },
              { label: 'Protein',  value: result.nutrition.protein,  unit: 'g',    color: '#4ECDC4' },
              { label: 'Carbs',    value: result.nutrition.carbs,    unit: 'g',    color: '#45B7D1' },
              { label: 'Fat',      value: result.nutrition.fat,      unit: 'g',    color: '#96CEB4' },
              { label: 'Fiber',    value: result.nutrition.fiber,    unit: 'g',    color: '#FFEAA7' },
              { label: 'Sugar',    value: result.nutrition.sugar,    unit: 'g',    color: '#DDA0DD' },
            ].map(m => (
              <View key={m.label} style={styles.macroItem}>
                <Text style={[styles.macroValue, { color: m.color }]}>
                  {m.value?.toFixed(1)}
                </Text>
                <Text style={styles.macroUnit}>{m.unit}</Text>
                <Text style={styles.macroLabel}>{m.label}</Text>
              </View>
            ))}
          </View>
        </View>
      )}

      {/* Other predictions */}
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Other possibilities</Text>
        {result?.predictions?.slice(1).map((p, i) => (
          <View key={i} style={styles.predRow}>
            <Text style={styles.predFood}>{p.food}</Text>
            <Text style={styles.predConf}>
              {(p.confidence * 100).toFixed(0)}%
            </Text>
          </View>
        ))}
      </View>

      {/* Actions */}
      <View style={styles.actionRow}>
        <TouchableOpacity style={styles.logBtn} onPress={logMeal}>
          <Ionicons name="add-circle" size={20} color="#fff" />
          <Text style={styles.logBtnText}>Log Meal</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.resetBtn} onPress={reset}>
          <Text style={styles.resetText}>Scan Again</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  )
}

const styles = StyleSheet.create({
  container:     { flex: 1, backgroundColor: COLORS.background },
  header:        { padding: 24, paddingTop: 60, backgroundColor: COLORS.primary },
  title:         { fontSize: 28, fontWeight: 'bold', color: '#fff' },
  subtitle:      { fontSize: 14, color: 'rgba(255,255,255,0.8)', marginTop: 4 },
  uploadArea:    { margin: 16, borderRadius: 12, overflow: 'hidden',
                   backgroundColor: '#fff', minHeight: 300,
                   justifyContent: 'center', alignItems: 'center' },
  placeholder:   { alignItems: 'center', padding: 48 },
  placeholderText: { fontSize: 16, color: COLORS.secondary,
                     marginTop: 16, textAlign: 'center' },
  placeholderSub: { fontSize: 12, color: COLORS.secondary,
                    marginTop: 8, textAlign: 'center' },
  preview:       { width: '100%', height: 300 },
  btnRow:        { flexDirection: 'row', margin: 16, gap: 12 },
  uploadBtn:     { flex: 1, flexDirection: 'row', backgroundColor: COLORS.secondary,
                   padding: 16, borderRadius: 12,
                   justifyContent: 'center', alignItems: 'center', gap: 8 },
  uploadBtnText: { color: '#fff', fontWeight: '600' },
  analyseBtn:    { flex: 2, flexDirection: 'row', backgroundColor: COLORS.primary,
                   padding: 16, borderRadius: 12,
                   justifyContent: 'center', alignItems: 'center', gap: 8 },
  analyseBtnText: { color: '#fff', fontWeight: '600', fontSize: 16 },
  resultContainer: { flex: 1, backgroundColor: COLORS.background },
  resultImage:   { width: '100%', height: 250 },
  card:          { backgroundColor: '#fff', margin: 16, marginBottom: 0,
                   borderRadius: 12, padding: 16, elevation: 2 },
  foodName:      { fontSize: 24, fontWeight: 'bold', textTransform: 'capitalize' },
  confidence:    { fontSize: 14, color: COLORS.secondary, marginTop: 4 },
  categoryBadge: { alignSelf: 'flex-start', paddingHorizontal: 12,
                   paddingVertical: 4, borderRadius: 20, marginTop: 8 },
  categoryText:  { fontSize: 12, fontWeight: '500', textTransform: 'capitalize' },
  sectionTitle:  { fontSize: 16, fontWeight: '600', marginBottom: 12 },
  macroGrid:     { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  macroItem:     { alignItems: 'center', width: '30%' },
  macroValue:    { fontSize: 20, fontWeight: 'bold' },
  macroUnit:     { fontSize: 11, color: COLORS.secondary },
  macroLabel:    { fontSize: 12, color: COLORS.secondary, marginTop: 2 },
  predRow:       { flexDirection: 'row', justifyContent: 'space-between',
                   paddingVertical: 8, borderBottomWidth: 0.5,
                   borderBottomColor: '#F2F2F7' },
  predFood:      { fontSize: 14, textTransform: 'capitalize' },
  predConf:      { fontSize: 14, color: COLORS.secondary },
  actionRow:     { flexDirection: 'row', margin: 16, gap: 12 },
  logBtn:        { flex: 2, flexDirection: 'row', backgroundColor: COLORS.primary,
                   padding: 16, borderRadius: 12,
                   justifyContent: 'center', alignItems: 'center', gap: 8 },
  logBtnText:    { color: '#fff', fontWeight: '600' },
  resetBtn:      { flex: 1, padding: 16, borderRadius: 12,
                   borderWidth: 1, borderColor: COLORS.primary,
                   justifyContent: 'center', alignItems: 'center' },
  resetText:     { color: COLORS.primary, fontWeight: '600' },
})