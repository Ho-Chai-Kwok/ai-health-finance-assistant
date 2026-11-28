import { useState, useEffect } from 'react'
import {
  View, Text, StyleSheet, TextInput,
  TouchableOpacity, ScrollView, ActivityIndicator
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { tradingApi } from '../services/tradingApi'
import { COLORS } from '../constants/colors'
import { PriceChart, RsiChart, ScoreBreakdown } from '../components/StockCharts'

const pctText = (v) => (v == null ? '–' : `${v > 0 ? '+' : ''}${Number(v).toFixed(1)}%`)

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

    <ScoreBreakdown score={result.score} factors={result.factors} />
    <PriceChart chart={result.chart} />
    <RsiChart chart={result.chart} />

    {result.indicators?.price != null && (
      <View style={styles.indGrid}>
        {[
          ['1 month',  pctText(result.indicators.change_1m)],
          ['3 months', pctText(result.indicators.change_3m)],
          ['6 months', pctText(result.indicators.change_6m)],
          ['52-week range', `$${result.indicators.low_52w} – $${result.indicators.high_52w}`],
          ['Volatility', `${result.indicators.volatility}% / yr`],
          ['Max drawdown', `${result.indicators.max_drawdown}%`],
          ['MACD', result.indicators.macd_hist > 0 ? 'Bullish' : 'Bearish'],
          ['50-day avg', `$${result.indicators.sma50}`],
        ].map(([label, value]) => (
          <View key={label} style={styles.indItem}>
            <Text style={styles.metricLabel}>{label}</Text>
            <Text style={[styles.indValue, String(value).startsWith('+') && { color: COLORS.success },
              String(value).startsWith('-') && { color: COLORS.danger }]}>{value}</Text>
          </View>
        ))}
      </View>
    )}

    <Text style={styles.reasoningTitle}>AI Analysis</Text>
    {/* Split reasoning by newlines and render each line */}
    {result.reasoning?.split('\n').filter(line => line.trim()).map((line, i) => (
      <Text key={i} style={[
        styles.reasoning,
        line.startsWith('Signal:') && { fontWeight: 'bold', color: '#fff' },
        line.startsWith('Bull') && { color: COLORS.success },
        line.startsWith('Bear') && { color: COLORS.danger },
        line.startsWith('Target') && { color: COLORS.primary, fontWeight: '600' },
      ]}>
        {line}
      </Text>
    ))}
    <Text style={styles.disclaimer}>Educational demo, not financial advice.</Text>
  </View>
)}
      {loading && !result && (
        <View style={styles.card}>
          <ActivityIndicator color="#4DA3FF" />
          <Text style={styles.loadingText}>Analysing {ticker || 'stock'}: prices, news, indicators… (about 10 s)</Text>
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
            <Text style={styles.watchPrice}>${s.price}</Text>
            <Text style={[styles.watchChange, { color: (s.change_1m ?? 0) >= 0 ? COLORS.success : COLORS.danger }]}>
              {s.change_1m != null ? `${pctText(s.change_1m)} 1m` : ''}
            </Text>
            <Text style={[styles.watchSignal, { color: signalColor(s.signal) }]}>
              {s.signal}{s.score != null ? ` ${s.score > 0 ? '+' : ''}${s.score}` : ''}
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
  // Result header (these were missing, so the card rendered unstyled)
  signalHeader:   { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  signalBadge:    { paddingVertical: 8, paddingHorizontal: 16, borderRadius: 10 },
  signalText:     { color: '#fff', fontWeight: '800', fontSize: 18, letterSpacing: 1 },
  metricsRow:     { flexDirection: 'row', marginTop: 14, backgroundColor: '#1A1A1A', borderRadius: 12, padding: 10 },
  metric:         { flex: 1, alignItems: 'center' },
  metricLabel:    { color: '#8E8E93', fontSize: 12 },
  metricValue:    { color: '#fff', fontSize: 15, fontWeight: '700', marginTop: 3 },
  reasoningTitle: { color: '#fff', fontSize: 16, fontWeight: '700', marginTop: 16, marginBottom: 6 },
  indGrid: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 12, backgroundColor: '#1A1A1A', borderRadius: 12, padding: 8 },
  indItem: { width: '50%', padding: 6 },
  indValue: { color: '#fff', fontSize: 14, fontWeight: '600', marginTop: 2 },
  disclaimer: { color: '#777', fontSize: 11, marginTop: 12, textAlign: 'center' },
  loadingText: { color: '#9A9A9A', textAlign: 'center', marginTop: 10, fontSize: 13 },
  watchPrice: { color: '#E5E5EA', fontSize: 14, width: 80, textAlign: 'right' },
  watchChange: { fontSize: 13, width: 80, textAlign: 'right' },
  watchSignal: { fontSize: 13, fontWeight: '700', width: 70, textAlign: 'right' },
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