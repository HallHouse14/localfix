// Tab navigator with role-based views
import { Tabs } from 'expo-router';
import { useAuth } from '../../src/contexts/AuthContext';
import { Ionicons } from '@expo/vector-icons';

export default function TabsLayout() {
  const { user } = useAuth();

  if (!user) {
    return null;
  }

  const isHomeowner = user.role === 'homeowner';
  const isContractor = user.role === 'contractor';

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: '#007AFF',
        tabBarInactiveTintColor: '#8E8E93',
        tabBarStyle: {
          backgroundColor: '#FFF',
          borderTopColor: '#E5E5E5',
          borderTopWidth: 1,
          height: 88,
          paddingBottom: 30,
          paddingTop: 8,
        },
      }}
    >
      {isHomeowner && (
        <>
          <Tabs.Screen
            name="home"
            options={{
              title: 'Jobs',
              tabBarIcon: ({ color, size }) => (
                <Ionicons name="home-outline" size={size} color={color} />
              ),
            }}
          />
          <Tabs.Screen
            name="post-job"
            options={{
              title: 'Post Job',
              tabBarIcon: ({ color, size }) => (
                <Ionicons name="add-circle-outline" size={size} color={color} />
              ),
            }}
          />
        </>
      )}

      {isContractor && (
        <>
          <Tabs.Screen
            name="home"
            options={{
              title: 'Bid Rooms',
              tabBarIcon: ({ color, size }) => (
                <Ionicons name="hammer-outline" size={size} color={color} />
              ),
            }}
          />
          <Tabs.Screen
            name="profile"
            options={{
              title: 'Profile',
              tabBarIcon: ({ color, size }) => (
                <Ionicons name="person-outline" size={size} color={color} />
              ),
            }}
          />
        </>
      )}

      <Tabs.Screen
        name="account"
        options={{
          title: 'Account',
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="settings-outline" size={size} color={color} />
          ),
        }}
      />
    </Tabs>
  );
}
