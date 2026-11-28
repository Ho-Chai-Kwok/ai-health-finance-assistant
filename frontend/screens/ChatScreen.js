import { useState, useRef } from 'react'
import {
  View, Text, StyleSheet, TextInput, TouchableOpacity,
  ScrollView, ActivityIndicator, KeyboardAvoidingView
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { tradingApi } from '../services/tradingApi'
import { COLORS } from '../constants/colors'

const SUGGESTIONS = [
  "What are the highest protein foods?",
  "Best foods for weight loss?",
  "How much protein should I eat daily?",
  "What should I eat before a workout?",
]

export default function ChatScreen() {
  const [messages, setMessages] = useState([{
    role: 'assistant',
    content: 'Hi! I\'m your AI nutrition assistant powered by your food database. Ask me anything about nutrition, food choices, or meal planning! 🥗'
  }])
  const [input, setInput]     = useState('')
  const [loading, setLoading] = useState(false)
  const scrollRef = useRef(null)

  const send = async (text) => {
    const q = text || input.trim()
    if (!q) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: q }])
    setLoading(true)
    try {
      const data = await tradingApi.askFoodQuestion(q)
      setMessages(prev => [...prev, {
        role:    'assistant',
        content: data.answer || data.message || 'Sorry, I could not get an answer. Please try again.',
        sources: data.sources
      }])
    } catch {
      setMessages(prev => [...prev, {
        role:    'assistant',
        content: 'Sorry, I could not connect to the AI. Is the API running?'
      }])
    } finally {
      setLoading(false)
      setTimeout(() => scrollRef.current?.scrollToEnd(), 100)
    }
  }

  return (
    <KeyboardAvoidingView style={styles.container} behavior="padding">
      <View style={styles.header}>
        <Text style={styles.title}>Nutrition AI 🤖</Text>
        <Text style={styles.subtitle}>Powered by your food database</Text>
      </View>

      {/* Suggestion chips */}
      {messages.length === 1 && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false}
          style={styles.suggestions} contentContainerStyle={{ padding: 12, gap: 8 }}>
          {SUGGESTIONS.map((s, i) => (
            <TouchableOpacity key={i} style={styles.chip} onPress={() => send(s)}>
              <Text style={styles.chipText}>{s}</Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      )}

      <ScrollView ref={scrollRef} style={styles.messages}>
        {messages.map((msg, i) => (
          <View key={i} style={[styles.bubble,
            msg.role === 'user' ? styles.userBubble : styles.aiBubble]}>
            <Text style={[styles.bubbleText,
              msg.role === 'user' ? styles.userText : styles.aiText]}>
              {msg.content}
            </Text>
            {msg.sources?.length > 0 && (
              <Text style={styles.sources}>
                📚 {msg.sources.slice(0, 3).join(', ')}
              </Text>
            )}
          </View>
        ))}
        {loading && (
          <View style={[styles.bubble, styles.aiBubble]}>
            <ActivityIndicator size="small" color={COLORS.primary} />
          </View>
        )}
      </ScrollView>

      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder="Ask about nutrition..."
          value={input}
          onChangeText={setInput}
          onSubmitEditing={() => send()}
          returnKeyType="send"
          multiline
        />
        <TouchableOpacity style={styles.sendBtn} onPress={() => send()}>
          <Ionicons name="send" size={20} color="#fff" />
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  )
}

const styles = StyleSheet.create({
  container:   { flex: 1, backgroundColor: COLORS.background },
  header:      { padding: 24, paddingTop: 60, backgroundColor: '#5856D6' },
  title:       { fontSize: 28, fontWeight: 'bold', color: '#fff' },
  subtitle:    { fontSize: 14, color: 'rgba(255,255,255,0.7)', marginTop: 4 },
  suggestions: { maxHeight: 60, flexGrow: 0 },
  chip:        { backgroundColor: '#fff', paddingHorizontal: 14, paddingVertical: 8,
                 borderRadius: 20, borderWidth: 1, borderColor: '#E5E5EA' },
  chipText:    { fontSize: 13, color: COLORS.text },
  messages:    { flex: 1, padding: 16 },
  bubble:      { maxWidth: '80%', padding: 12, borderRadius: 16, marginBottom: 8 },
  userBubble:  { backgroundColor: COLORS.primary, alignSelf: 'flex-end',
                 borderBottomRightRadius: 4 },
  aiBubble:    { backgroundColor: '#fff', alignSelf: 'flex-start',
                 borderBottomLeftRadius: 4, elevation: 1 },
  bubbleText:  { fontSize: 15, lineHeight: 20 },
  userText:    { color: '#fff' },
  aiText:      { color: COLORS.text },
  sources:     { fontSize: 11, color: COLORS.secondary,
                 marginTop: 6, fontStyle: 'italic' },
  inputRow:    { flexDirection: 'row', padding: 12, backgroundColor: '#fff',
                 gap: 8, borderTopWidth: 0.5, borderTopColor: '#E5E5EA' },
  input:       { flex: 1, borderWidth: 1, borderColor: '#E5E5EA',
                 borderRadius: 20, paddingHorizontal: 16,
                 paddingVertical: 8, fontSize: 15, maxHeight: 100 },
  sendBtn:     { backgroundColor: COLORS.primary, width: 44, height: 44,
                 borderRadius: 22, justifyContent: 'center', alignItems: 'center' },
})