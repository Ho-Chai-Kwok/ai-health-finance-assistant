// components/MacroCard.js
import { View, Text, StyleSheet } from 'react-native'
import { COLORS } from '../../constants/colors'

const MACRO_COLORS = {
  Calories: '#FF6B6B',
  Protein:  '#4ECDC4',
  Carbs:    '#45B7D1',
  Fat:      '#96CEB4',
  Fiber:    '#F7DC6F',
  Sugar:    '#DDA0DD',
}

export default function MacroCard({ nutrition }) {
  if (!nutrition) return null

  const macros = [
    { label: 'Calories', value: nutrition.calories, unit: 'kcal' },
    { label: 'Protein',  value: nutrition.protein,  unit: 'g' },
    { label: 'Carbs',    value: nutrition.carbs,    unit: 'g' },
    { label: 'Fat',      value: nutrition.fat,      unit: 'g' },
    { label: 'Fiber',    value: nutrition.fiber,    unit: 'g' },
    { label: 'Sugar',    value: nutrition.sugar,    unit: 'g' },
  ]

  return (
    <View style={styles.container}>
      <Text style={styles.foodName}>{nutrition.name}</Text>
      <View style={styles.grid}>
        {macros.map(macro => (
          <View key={macro.label} style={styles.macroItem}>
            <Text style={[styles.value, { color: MACRO_COLORS[macro.label] }]}>
              {macro.value?.toFixed(1)}
            </Text>
            <Text style={styles.unit}>{macro.unit}</Text>
            <Text style={styles.label}>{macro.label}</Text>
          </View>
        ))}
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  container: { backgroundColor: '#fff', borderRadius: 12,
               padding: 16, elevation: 2,
               shadowColor: '#000', shadowOpacity: 0.05, shadowRadius: 8 },
  foodName:  { fontSize: 16, fontWeight: '600', color: COLORS.text,
               marginBottom: 12, textTransform: 'capitalize' },
  grid:      { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  macroItem: { alignItems: 'center', width: '30%' },
  value:     { fontSize: 22, fontWeight: 'bold' },
  unit:      { fontSize: 11, color: COLORS.secondary },
  label:     { fontSize: 12, color: COLORS.secondary, marginTop: 2 },
})