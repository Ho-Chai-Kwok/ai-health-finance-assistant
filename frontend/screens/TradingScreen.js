import { useState, useEffect } from 'react'
import {
  View, Text, StyleSheet, TextInput,
  TouchableOpacity, ScrollView, ActivityIndicator
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { tradingApi } from '../services/tradingApi'
import { COLORS } from '../constants/colors'

export default function TradingScreen() {
  const [ticker, setTicker] = useState('')
  const [result, setResult] = useState(null)
  const [watchlist, setWatchlist] = useState([])
  const [loading, setLoading] = useState(false)
  const [wLoading, setWLoading] = useState(false)

  useEffect(() => {
    loadWatchlist()
  }, [])

  const loadWatchlist = async () => {
    setWLoading(true)
    try {
      const data = await tradingApi.getWatchlist()
      setWatchlist(data?.watchlist || [])
    } catch (err) {
      console.log('Watchlist error:', err.message)
      setWatchlist([])
    } finally {
      setWLoading(false)
    }
  }

  const analyseStock = async (t) => {
    const sym = (t || ticker).toUpperCase().trim()
    if (!sym) return

    setLoading(true)
    setResult(null)

    try {
      const data = await tradingApi.analyseStock(sym)
      if (data?.error) {
        alert(data.message || 'Stock analysis failed')
        return
      }
      setResult(data)
    } catch (err) {
      console.log('Analyse error:', err.message)
      alert('Stock analysis failed')
    } finally {
      setLoading(false)
    }
  }

  const signalColor = (s) =>
    ({ BUY: COLORS.buy, SELL: COLORS.sell, HOLD: COLORS.hold }[s] || COLORS.secondary)

  const riskColor = (r) =>
    ({ HIGH: COLORS.danger, MEDIUM: COLORS.warning, LOW: COLORS.success }[r] || COLORS.secondary)

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Trading AI 📈</Text>
        <Text style={styles.subtitle}>AI-powered stock signals</Text>
      </View>

      {/* Search */}
      <View style={styles.searchCard}>
        <TextInput
          style={styles.input}
          placeholder="Enter ticker (AAPL, TSLA...)"
          value={ticker}
          onChangeText={t => setTicker(t.toUpperCase())}
          onSubmitEditing={() => analyseStock()}
        />

        <TouchableOpacity
          style={styles.searchBtn}
          onPress={() => analyseStock()}
          disabled={loading}
        >
          {loading
            ? <ActivityIndicator color="#fff" />
            : <Ionicons name="search" size={20} color="#fff" />
          }
        </TouchableOpacity>
      </View>

      {/* Result */}
      {result && (
  <View style={styles.card}>
    <View style={styles.signalHeader}>
      <View>
        <Text style={styles.tickerText}>{result.ticker}</Text>
        <Text style={styles.priceText}>
          ${typeof result.price === 'number' ? result.price.toFixed(2) : result.price || '0.00'}
        </Text>
      </View>
      <View style={[styles.signalBadge, { backgroundColor: signalColor(result.signal) }]}>
        <Text style={styles.signalText}>{result.signal}</Text>
      </View>
    </View>

    <View style={styles.metricsRow}>
      {[
        { label: 'Confidence', value: `${((result.confidence||0)*100).toFixed(0)}%` },
        { label: 'Risk',       value: result.risk_level, color: riskColor(result.risk_level) },
        { label: 'Sentiment',  value: result.sentiment },
      ].map((m, i) => (
        <View key={i} style={styles.metric}>
          <Text style={styles.metricLabel}>{m.label}</Text>
          <Text style={[styles.metricValue, m.color ? { color: m.color } : {}]}>
            {m.value}
          </Text>
        </View>
      ))}
    </View>

    <Text style={styles.reasoningTitle}>AI Analysis</Text>
    {/* Split reasoning by newlines and render each line */}
    {result.reasoning?.split('\n').filter(line => line.trim()).map((line, i) => (
      <Text key={i} style={[
        styles.reasoning,
        line.startsWith('Signal:') && { fontWeight: 'bold', color: COLORS.text },
        line.startsWith('Bull') && { color: COLORS.success },
        line.startsWith('Bear') && { color: COLORS.danger },
        line.startsWith('Target') && { color: COLORS.primary, fontWeight: '600' },
      ]}>
        {line}cd
      </Text>
    ))}
  </View>
)}

      {/* Watchlist */}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>Watchlist</Text>

        {wLoading ? (
          <ActivityIndicator />
        ) : watchlist.map((s, i) => (
          <TouchableOpacity
            key={i}
            onPress={() => analyseStock(s.ticker)}
            style={styles.watchRow}
          >
            <Text style={styles.watchTicker}>{s.ticker}</Text>
            <Text>${s.price}</Text>
            <Text style={{ color: signalColor(s.signal) }}>
              {s.signal}
            </Text>
          </TouchableOpacity>
        ))}

        {!wLoading && watchlist.length === 0 && (
          <Text style={{ color: '#999', textAlign: 'center' }}>
            No watchlist data
          </Text>
        )}
      </View>
    </ScrollView>
  )
}
 const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f0f0f',
    padding: 16
  },
  header: {
    marginTop: 40,
    marginBottom: 20
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#fff'
  },
  subtitle: {
    color: '#aaa',
    marginTop: 4
  },
  searchCard: {
    flexDirection: 'row',
    marginBottom: 20,
    alignItems: 'center'
  },
  input: {
    flex: 1,
    backgroundColor: '#1e1e1e',
    color: '#fff',
    padding: 12,
    borderRadius: 8,
    marginRight: 10
  },
  searchBtn: {
    backgroundColor: '#4f46e5',
    padding: 12,
    borderRadius: 8
  },
  card: {
    backgroundColor: '#1a1a1a',
    padding: 16,
    borderRadius: 12,
    marginBottom: 16
  },
  cardTitle: {
    color: '#fff',
    fontSize: 18,
    marginBottom: 10,
    fontWeight: '600'
  },
  tickerText: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#fff'
  },
  priceText: {
    fontSize: 18,
    color: '#aaa',
    marginVertical: 6
  },
  reasoning: {
    color: '#bbb',
    marginTop: 10
  },
  watchRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: '#2a2a2a'
  },
  watchTicker: {
    color: '#fff',
    fontWeight: 'bold'
  }
})