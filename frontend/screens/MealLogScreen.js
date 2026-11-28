import { useState, useEffect } from 'react'
import { useUser } from '../services/supabase'
import GramsInput, { parseGrams } from '../components/GramsInput'
import {
  View, Text, StyleSheet, ScrollView, TextInput,
  TouchableOpacity, ActivityIndicator, RefreshControl
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { foodApi } from '../services/foodApi'
import { COLORS } from '../constants/colors'

export default function MealLogScreen() {
  const [history, setHistory]         = useState([])
  const [search, setSearch]           = useState('')
  const [searchResult, setSearchResult] = useState(null)
  const [grams, setGrams]             = useState('100')
  const [loading, setLoading]         = useState(false)
  const [options, setOptions]         = useState([])
  const [refreshing, setRefreshing]   = useState(false)

  const user = useUser()
  useEffect(() => { loadHistory() }, [user?.id])

  const loadHistory = async () => {
    try { setHistory(await foodApi.getMealHistory()) } catch {}
  }

  const onRefresh = async () => {
    setRefreshing(true)
    await loadHistory()
    setRefreshing(false)
  }

 const searchFood = async () => {
  if (!search.trim()) return
  setLoading(true)
  try {
    const data = await foodApi.lookupFood(encodeURIComponent(search.trim()))
    if (!Array.isArray(data) || !data.length) { setOptions([]); setSearchResult(null); alert('Food not found'); return }
    setOptions(data)
    setSearchResult(data[0])
  } catch { alert('Food not found') }
  finally { setLoading(false) }
}

  const logFood = async () => {
    if (!searchResult) return
    if (!parseGrams(grams)) { alert('Enter how many grams you ate'); return }
    try {
      const res = await foodApi.logMeal('manual entry', [{
        name: searchResult.name, quantity: parseGrams(grams) / 100
      }])
      if (res.error) { alert(res.error); return }
      alert(`✅ ${parseGrams(grams)} g of ${searchResult.name.replace(/ \(ai estimate\)$/, '')} logged!`)
      setSearch(''); setSearchResult(null); setOptions([]); setGrams('100')
      loadHistory()
    } catch { alert('Could not log meal') }
  }

  const today = new Date().toISOString().split('T')[0]
  const todayMeals = history.filter(m => m.date === today)
  const totals = todayMeals.reduce(
    (a, m) => ({ calories: a.calories + (m.calories||0), protein: a.protein + (m.protein||0) }),
    { calories: 0, protein: 0 }
  )

  return (
    <ScrollView
      style={styles.container}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
    >
      <View style={styles.header}>
        <Text style={styles.title}>Meal Log 🍽️</Text>
      </View>

      {/* Today summary */}
      <View style={styles.summaryCard}>
        <Text style={styles.summaryTitle}>Today</Text>
        <View style={styles.summaryRow}>
          {[
            { label: 'Calories', value: Math.round(totals.calories) },
            { label: 'Protein',  value: `${totals.protein.toFixed(1)}g` },
            { label: 'Meals',    value: todayMeals.length },
          ].map((s, i) => (
            <View key={i} style={styles.summaryItem}>
              <Text style={styles.summaryValue}>{s.value}</Text>
              <Text style={styles.summaryLabel}>{s.label}</Text>
            </View>
          ))}
        </View>
      </View>

      {/* Food search */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Log Food</Text>
        <View style={styles.searchRow}>
          <TextInput
            style={styles.input}
            placeholder="Search food..."
            value={search}
            onChangeText={setSearch}
            onSubmitEditing={searchFood}
          />
          <TouchableOpacity style={styles.searchBtn} onPress={searchFood}>
            {loading
              ? <ActivityIndicator color="#fff" size="small" />
              : <Ionicons name="search" size={18} color="#fff" />
            }
          </TouchableOpacity>
        </View>

        {searchResult && (
          <View style={styles.resultBox}>
            <Text style={styles.resultName}>{searchResult.name.replace(/ \(ai estimate\)$/, '')}</Text>
            {searchResult.source === 'ai_estimate' && (
              <Text style={styles.aiNote}>✨ AI estimate (not in the USDA database)</Text>
            )}
            <Text style={styles.resultMacros}>
              For {parseGrams(grams) || 0} g: {Math.round(searchResult.calories * parseGrams(grams) / 100)} cal |{' '}
              {(searchResult.protein * parseGrams(grams) / 100).toFixed(1)}g protein |{' '}
              {(searchResult.carbs * parseGrams(grams) / 100).toFixed(1)}g carbs |{' '}
              {(searchResult.fat * parseGrams(grams) / 100).toFixed(1)}g fat
            </Text>
            <Text style={styles.per100}>
              Per 100 g: {searchResult.calories} cal · {searchResult.protein}g protein
            </Text>
            {options.length > 1 && (
              <View style={styles.options}>
                <Text style={styles.optionsLabel}>Not quite? Other matches:</Text>
                {options.filter(o => o.name !== searchResult.name).slice(0, 4).map(o => (
                  <TouchableOpacity key={o.name} onPress={() => setSearchResult(o)}>
                    <Text style={styles.option}>• {o.name.replace(/ \(ai estimate\)$/, ' (AI estimate)')}</Text>
                  </TouchableOpacity>
                ))}
              </View>
            )}
            <GramsInput value={grams} onChange={setGrams} />
            <TouchableOpacity style={styles.logBtn} onPress={logFood}>
              <Ionicons name="add-circle" size={18} color="#fff" />
              <Text style={styles.logBtnText}>Add to Log</Text>
            </TouchableOpacity>
          </View>
        )}
      </View>

      {/* History */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>History</Text>
        {history.length === 0 ? (
          <Text style={styles.emptyText}>{user ? 'No meals yet. Start scanning!' : 'Sign in (Account tab) to save and see your meals.'}</Text>
        ) : history.map((meal, i) => (
          <View key={i} style={styles.historyRow}>
            <View>
              <Text style={styles.mealName}>{meal.meal}</Text>
              <Text style={styles.mealDate}>{meal.date}</Text>
            </View>
            <View style={styles.mealRight}>
              <Text style={styles.mealCal}>{Math.round(meal.calories)} cal</Text>
              <Text style={styles.mealPro}>{meal.protein?.toFixed(1)}g protein</Text>
            </View>
          </View>
        ))}
      </View>
    </ScrollView>
  )
}

const styles = StyleSheet.create({
  container:    { flex: 1, backgroundColor: COLORS.background },
  header:       { padding: 24, paddingTop: 60, backgroundColor: COLORS.success },
  title:        { fontSize: 28, fontWeight: 'bold', color: '#fff' },
  summaryCard:  { backgroundColor: '#fff', margin: 16, borderRadius: 12,
                  padding: 16, elevation: 2 },
  summaryTitle: { fontSize: 13, color: COLORS.secondary, marginBottom: 10 },
  summaryRow:   { flexDirection: 'row', justifyContent: 'space-around' },
  summaryItem:  { alignItems: 'center' },
  summaryValue: { fontSize: 26, fontWeight: 'bold', color: COLORS.primary },
  summaryLabel: { fontSize: 12, color: COLORS.secondary, marginTop: 2 },
  card:         { backgroundColor: '#fff', margin: 16, marginBottom: 0,
                  borderRadius: 12, padding: 16, elevation: 2 },
  cardTitle:    { fontSize: 16, fontWeight: '600', marginBottom: 12 },
  searchRow:    { flexDirection: 'row', gap: 8 },
  input:        { flex: 1, borderWidth: 1, borderColor: '#E5E5EA',
                  borderRadius: 8, padding: 10, fontSize: 15 },
  searchBtn:    { backgroundColor: COLORS.primary, borderRadius: 8,
                  width: 44, justifyContent: 'center', alignItems: 'center' },
  resultBox:    { marginTop: 12, padding: 12,
                  backgroundColor: '#F2F2F7', borderRadius: 8 },
  resultName:   { fontSize: 15, fontWeight: '600', textTransform: 'capitalize' },
  resultMacros: { fontSize: 13, color: COLORS.secondary, marginTop: 4 },
  qtyRow:       { flexDirection: 'row', alignItems: 'center', marginTop: 8, gap: 8 },
  qtyLabel:     { fontSize: 13, color: COLORS.secondary },
  qtyInput:     { borderWidth: 1, borderColor: '#E5E5EA', borderRadius: 6,
                  padding: 6, width: 60, textAlign: 'center' },
  logBtn:       { flexDirection: 'row', backgroundColor: COLORS.primary,
                  padding: 10, borderRadius: 8, marginTop: 10,
                  justifyContent: 'center', alignItems: 'center', gap: 6 },
  logBtnText:   { color: '#fff', fontWeight: '600' },
  per100:       { fontSize: 11, color: COLORS.secondary, marginTop: 2 },
  aiNote:       { fontSize: 12, color: '#5856D6', marginTop: 2 },
  options:      { marginTop: 10 },
  optionsLabel: { fontSize: 12, color: '#8E8E93', marginBottom: 4 },
  option:       { fontSize: 13, color: '#007AFF', paddingVertical: 3 },
  historyRow:   { flexDirection: 'row', justifyContent: 'space-between',
                  alignItems: 'center', paddingVertical: 10,
                  borderBottomWidth: 0.5, borderBottomColor: '#F2F2F7' },
  mealName:     { fontSize: 14, fontWeight: '500', textTransform: 'capitalize' },
  mealDate:     { fontSize: 12, color: COLORS.secondary },
  mealRight:    { alignItems: 'flex-end' },
  mealCal:      { fontSize: 14, fontWeight: '600', color: COLORS.primary },
  mealPro:      { fontSize: 12, color: COLORS.secondary },
  emptyText:    { color: COLORS.secondary, textAlign: 'center', padding: 16 },
})