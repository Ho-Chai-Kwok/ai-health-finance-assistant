// components/LoadingSpinner.js
import { View, Text, ActivityIndicator, StyleSheet } from 'react-native'
import { COLORS } from '../constants/colors'

export default function LoadingSpinner({ message = 'Loading...' }) {
  return (
    <View style={styles.container}>
      <ActivityIndicator size="large" color={COLORS.primary} />
      <Text style={styles.message}>{message}</Text>
    </View>
  )
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: 'center',
               alignItems: 'center', padding: 32 },
  message:   { fontSize: 15, color: COLORS.secondary,
               marginTop: 12, textAlign: 'center' },
})