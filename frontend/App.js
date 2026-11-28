import { NavigationContainer } from '@react-navigation/native'
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs'
import { Ionicons } from '@expo/vector-icons'
import HomeScreen    from './screens/HomeScreen'
import ScanScreen    from './screens/ScanScreen'
import MealLogScreen from './screens/MealLogScreen'
import TradingScreen from './screens/TradingScreen'
import ChatScreen    from './screens/ChatScreen'
import AccountScreen from './screens/AccountScreen'

const Tab = createBottomTabNavigator()

export default function App() {
  return (
    <NavigationContainer
      documentTitle={{ formatter: (options, route) => `${route?.name ?? 'Home'} · AI Health Finance Assistant` }}
    >
      <Tab.Navigator
        screenOptions={({ route }) => ({
          tabBarIcon: ({ color, size }) => {
            const icons = {
              Home:    'home',
              Scan:    'camera',
              Meals:   'restaurant',
              Trading: 'trending-up',
              Chat:    'chatbubble',
              Account: 'person'
            }
            return <Ionicons name={icons[route.name]} size={size} color={color} />
          },
          tabBarActiveTintColor:   '#007AFF',
          tabBarInactiveTintColor: 'gray',
          headerShown: false
        })}
      >
        <Tab.Screen name="Home"    component={HomeScreen} />
        <Tab.Screen name="Scan"    component={ScanScreen} />
        <Tab.Screen name="Meals"   component={MealLogScreen} />
        <Tab.Screen name="Trading" component={TradingScreen} />
        <Tab.Screen name="Chat"    component={ChatScreen} />
        <Tab.Screen name="Account" component={AccountScreen} />
      </Tab.Navigator>
    </NavigationContainer>
  )
}