// Contractor profile screen
import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { useAuth } from '../../src/contexts/AuthContext';
import { api } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';

const AVAILABILITY_OPTIONS = [
  { value: 'available_now', label: 'Available Now', icon: 'checkmark-circle', color: '#34C759' },
  { value: 'available_2hrs', label: 'Available in 2 Hours', icon: 'time', color: '#FF9500' },
  { value: 'scheduled', label: 'By Schedule', icon: 'calendar', color: '#007AFF' },
  { value: 'offline', label: 'Offline', icon: 'close-circle', color: '#8E8E93' },
];

export default function ProfileScreen() {
  const { user, refreshUser } = useAuth();
  const [loading, setLoading] = useState(false);

  const hasProfile = user?.contractor_profile !== undefined;
  const profile = user?.contractor_profile;

  const handleAvailabilityChange = async (status: string) => {
    setLoading(true);
    try {
      await api.updateAvailability(status);
      await refreshUser();
      Alert.alert('Success', 'Availability updated');
    } catch (error: any) {
      Alert.alert('Error', error.message || 'Failed to update availability');
    } finally {
      setLoading(false);
    }
  };

  if (!hasProfile) {
    return (
      <View style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.headerTitle}>Contractor Profile</Text>
          <Text style={styles.headerSubtitle}>Complete your profile to receive bids</Text>
        </View>
        <View style={styles.emptyContainer}>
          <Ionicons name="person-add-outline" size={64} color="#CCC" />
          <Text style={styles.emptyTitle}>Profile Setup Required</Text>
          <Text style={styles.emptyText}>
            You need to complete your contractor profile before you can bid on jobs.
          </Text>
          <TouchableOpacity style={styles.primaryButton}>
            <Text style={styles.primaryButtonText}>Complete Profile</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>{profile?.business_name}</Text>
        <View style={styles.verificationBadge}>
          <Ionicons
            name={
              profile?.verification_status === 'approved'
                ? 'checkmark-circle'
                : 'time-outline'
            }
            size={16}
            color={
              profile?.verification_status === 'approved' ? '#34C759' : '#FF9500'
            }
          />
          <Text style={styles.verificationText}>
            {profile?.verification_status === 'approved'
              ? 'Verified'
              : 'Pending Verification'}
          </Text>
        </View>
      </View>

      <View style={styles.content}>
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Availability Status</Text>
          <View style={styles.availabilityGrid}>
            {AVAILABILITY_OPTIONS.map((option) => (
              <TouchableOpacity
                key={option.value}
                style={[
                  styles.availabilityButton,
                  profile?.availability_status === option.value &&
                    styles.availabilityButtonActive,
                ]}
                onPress={() => handleAvailabilityChange(option.value)}
                disabled={loading}
              >
                <Ionicons
                  name={option.icon as any}
                  size={24}
                  color={
                    profile?.availability_status === option.value
                      ? option.color
                      : '#999'
                  }
                />
                <Text
                  style={[
                    styles.availabilityLabel,
                    profile?.availability_status === option.value &&
                      styles.availabilityLabelActive,
                  ]}
                >
                  {option.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Trades</Text>
          <View style={styles.tradesList}>
            {profile?.trades.map((trade) => (
              <View key={trade} style={styles.tradeChip}>
                <Text style={styles.tradeChipText}>
                  {trade.replace('_', ' ').toUpperCase()}
                </Text>
              </View>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Service Area</Text>
          <View style={styles.infoCard}>
            <Ionicons name="location" size={20} color="#007AFF" />
            <Text style={styles.infoText}>Greater Memphis Area</Text>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Rating</Text>
          <View style={styles.ratingCard}>
            <Text style={styles.ratingValue}>{profile?.rating.toFixed(1)}</Text>
            <Ionicons name="star" size={24} color="#FF9500" />
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8F9FA',
  },
  header: {
    backgroundColor: '#FFF',
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5E5',
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#1A1A1A',
    marginBottom: 8,
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#666',
  },
  verificationBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 8,
  },
  verificationText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '500',
  },
  content: {
    padding: 20,
  },
  section: {
    marginBottom: 32,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 16,
  },
  availabilityGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  availabilityButton: {
    width: '48%',
    backgroundColor: '#FFF',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    gap: 8,
    borderWidth: 2,
    borderColor: '#E5E5E5',
  },
  availabilityButtonActive: {
    borderColor: '#007AFF',
    backgroundColor: '#F0F8FF',
  },
  availabilityLabel: {
    fontSize: 12,
    color: '#666',
    textAlign: 'center',
  },
  availabilityLabelActive: {
    color: '#007AFF',
    fontWeight: '600',
  },
  tradesList: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  tradeChip: {
    backgroundColor: '#007AFF',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  tradeChipText: {
    color: '#FFF',
    fontSize: 12,
    fontWeight: '600',
  },
  infoCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: '#FFF',
    padding: 16,
    borderRadius: 8,
  },
  infoText: {
    fontSize: 16,
    color: '#333',
  },
  ratingCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: '#FFF',
    padding: 16,
    borderRadius: 8,
  },
  ratingValue: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#1A1A1A',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 40,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: '#333',
    marginTop: 16,
    marginBottom: 8,
  },
  emptyText: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
    lineHeight: 20,
    marginBottom: 24,
  },
  primaryButton: {
    backgroundColor: '#007AFF',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  primaryButtonText: {
    color: '#FFF',
    fontSize: 16,
    fontWeight: '600',
  },
});
