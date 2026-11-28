import { useState, useEffect } from 'react'
import { useUser } from '../services/supabase'
import { entryTitle, timeLabel, groupByDay, todayKey, dayLabel, localDay } from '../services/meals'
import {
  View, Text, ScrollView, StyleSheet,
  TouchableOpacity, RefreshControl
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { foodApi } from '../services/foodApi'
import { COLORS } from '../constants/colors'

export default function HomeScreen({ navigation }) {
  const [apiStatus, setApiStatus]   = useState('checking')
  const [history, setHistory]       = useState([])
  const [todayTotals, setTodayTotals] = useState({ calories: 0, protein: 0 })
  const [refreshing, setRefreshing] = useState(false)

  const user = useUser()
  useEffect(() => { loadData() }, [user?.id])

  const loadData = async () => {
    try {
      await foodApi.health()
      setApiStatus('online')
      const hist = await foodApi.getMealHistory()
      setHistory(hist)
      const today = groupByDay(hist).find(d => d.key === todayKey())
      setTodayTotals(today ? today.totals : { calories: 0, protein: 0, count: 0 })
    } catch {
      setApiStatus('offline')
    }
  }

  const onRefresh = async () => {
    setRefreshing(true)
    await loadData()
    setRefreshing(false)
  }

  return (
    <ScrollView
      style={styles.container}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
    >
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.greeting}>AI Health Finance Assistant</Text>
        <Text style={styles.subtitle}>Nutrition tracking and AI stock signals</Text>
        <View style={[styles.statusBadge,
          { backgroundColor: apiStatus === 'online' ? '#E8F5E9' : '#FFEBEE' }]}>
          <View style={[styles.dot,
            { backgroundColor: apiStatus === 'online' ? COLORS.success : COLORS.danger }]} />
          <Text style={styles.statusText}>
            {apiStatus === 'online' ? 'API Connected' : 'API Offline'}
          </Text>
        </View>
      </View>

      {/* Today summary */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Today's Nutrition</Text>
        <View style={styles.statsRow}>
          <View style={styles.stat}>
            <Text style={styles.statValue}>{Math.round(todayTotals.calories)}</Text>
            <Text style={styles.statLabel}>Calories</Text>
          </View>
          <View style={styles.stat}>
            <Text style={styles.statValue}>{todayTotals.protein.toFixed(1)}g</Text>
            <Text style={styles.statLabel}>Protein</Text>
          </View>
          <View style={styles.stat}>
            <Text style={styles.statValue}>{todayTotals.count || 0}</Text>
            <Text style={styles.statLabel}>Items</Text>
          </View>
        </View>
      </View>

      {/* Quick actions */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Quick Actions</Text>
        {[
          { name: 'Scan Food',       icon: 'camera',      screen: 'Scan',    color: COLORS.primary },
          { name: 'Log a Meal',      icon: 'restaurant',  screen: 'Meals',   color: COLORS.success },
          { name: 'Trading Signals', icon: 'trending-up', screen: 'Trading', color: '#5856D6' },
          { name: 'Ask AI',          icon: 'chatbubble',  screen: 'Chat',    color: COLORS.warning },
        ].map((action, i) => (
          <TouchableOpacity
            key={i}
            style={styles.actionRow}
            onPress={() => navigation.navigate(action.screen)}
          >
            <View style={[styles.actionIcon, { backgroundColor: action.color + '20' }]}>
              <Ionicons name={action.icon} size={20} color={action.color} />
            </View>
            <Text style={styles.actionText}>{action.name}</Text>
            <Ionicons name="chevron-forward" size={16} color={COLORS.secondary} />
          </TouchableOpacity>
        ))}
      </View>

      {/* Recent meals */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Recent Meals</Text>
        {history.length === 0 ? (
          <Text style={styles.emptyText}>{user ? 'No meals logged yet' : 'Sign in (Account tab) to keep your own meal log'}</Text>
        ) : history.slice(0, 5).map((meal, i) => (
          <View key={i} style={styles.mealRow}>
            <View style={{ flex: 1, paddingRight: 8 }}>
              <Text style={styles.mealName} numberOfLines={1}>{entryTitle(meal)}</Text>
              <Text style={styles.mealDate}>
                {localDay(meal.logged_at) === todayKey() ? '' : `${dayLabel(localDay(meal.logged_at))} · `}{timeLabel(meal.logged_at)} · {meal.grams} g
              </Text>
            </View>
            <Text style={styles.mealCal}>{Math.round(meal.calories)} kcal</Text>
          </View>
        ))}
      </View>
    </ScrollView>
  )
}

const styles = StyleSheet.create({
  container:   { flex: 1, backgroundColor: COLORS.background },
  header:      { padding: 24, paddingTop: 60, backgroundColor: COLORS.primary },
  greeting:    { fontSize: 28, fontWeight: 'bold', color: '#fff' },
  subtitle:    { fontSize: 14, color: 'rgba(255,255,255,0.8)', marginTop: 4 },
  statusBadge: { flexDirection: 'row', alignItems: 'center', marginTop: 12,
                 alignSelf: 'flex-start', paddingHorizontal: 10,
                 paddingVertical: 4, borderRadius: 12 },
  dot:         { width: 8, height: 8, borderRadius: 4, marginRight: 6 },
  statusText:  { fontSize: 12, fontWeight: '500' },
  card:        { backgroundColor: COLORS.card, margin: 16, marginBottom: 0,
                 borderRadius: 12, padding: 16,
                 shadowColor: '#000', shadowOpacity: 0.05,
                 shadowRadius: 8, elevation: 2 },
  cardTitle:   { fontSize: 16, fontWeight: '600', marginBottom: 12 },
  statsRow:    { flexDirection: 'row', justifyContent: 'space-around' },
  stat:        { alignItems: 'center' },
  statValue:   { fontSize: 28, fontWeight: 'bold', color: COLORS.primary },
  statLabel:   { fontSize: 12, color: COLORS.secondary, marginTop: 2 },
  actionRow:   { flexDirection: 'row', alignItems: 'center',
                 paddingVertical: 12, borderBottomWidth: 0.5,
                 borderBottomColor: '#F2F2F7' },
  actionIcon:  { width: 36, height: 36, borderRadius: 8,
                 justifyContent: 'center', alignItems: 'center', marginRight: 12 },
  actionText:  { flex: 1, fontSize: 15, color: COLORS.text },
  mealRow:     { flexDirection: 'row', justifyContent: 'space-between',
                 alignItems: 'center', paddingVertical: 10,
                 borderBottomWidth: 0.5, borderBottomColor: '#F2F2F7' },
  mealName:    { fontSize: 14, fontWeight: '500', textTransform: 'capitalize' },
  mealDate:    { fontSize: 12, color: COLORS.secondary },
  mealCal:     { fontSize: 14, fontWeight: '600', color: COLORS.primary },
  emptyText:   { color: COLORS.secondary, textAlign: 'center', padding: 16 },
})