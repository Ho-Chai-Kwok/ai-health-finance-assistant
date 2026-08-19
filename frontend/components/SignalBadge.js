// components/SignalBadge.js
import { View, Text, StyleSheet } from 'react-native'
import { COLORS } from '../../constants/colors'

export default function SignalBadge({ signal, size = 'normal' }) {
  const getColor = () => ({
    BUY:  COLORS.buy,
    SELL: COLORS.sell,
    HOLD: COLORS.hold
  }[signal] || COLORS.secondary)

  const isLarge = size === 'large'

  return (
    <View style={[styles.badge, { backgroundColor: getColor() },
      isLarge && styles.large]}>
      <Text style={[styles.text, isLarge && styles.largeText]}>
        {signal}
      </Text>
    </View>
  )
}

const styles = StyleSheet.create({
  badge:     { paddingHorizontal: 12, paddingVertical: 4,
               borderRadius: 20, alignSelf: 'flex-start' },
  text:      { color: '#fff', fontWeight: 'bold', fontSize: 12 },
  large:     { paddingHorizontal: 20, paddingVertical: 8 },
  largeText: { fontSize: 16 },
})