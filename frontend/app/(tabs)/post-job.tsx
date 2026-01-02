// Post Job screen (Homeowner only)
import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../src/services/api';
import { Trade } from '../../src/types';
import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';

const TRADES: { value: Trade; label: string; icon: string }[] = [
  { value: 'plumbing', label: 'Plumbing', icon: '💧' },
  { value: 'electrical', label: 'Electrical', icon: '⚡' },
  { value: 'lawn_landscaping', label: 'Lawn & Landscaping', icon: '🌿' },
  { value: 'painting', label: 'Painting', icon: '🎨' },
  { value: 'general_handyman', label: 'General Handyman', icon: '🔧' },
];

// Approved service area ZIP codes
const ALLOWED_SERVICE_ZIPS = [
  '30701', '30705', '30710', '30719', '30720', '30721', '30722',
  '30728', '30735', '30740', '30755', '30756', '30161',
];

// Bidding time limit options
const BIDDING_TIME_LIMITS: { value: string; label: string; description: string }[] = [
  { value: 'immediate_no_limit', label: 'Immediate (No Limit)', description: 'Accept bids anytime' },
  { value: '5_hours', label: '5 Hours', description: 'Bids accepted for 5 hours' },
  { value: '12_hours', label: '12 Hours', description: 'Bids accepted for 12 hours' },
  { value: '24_hours', label: '24 Hours', description: 'Bids accepted for 1 day' },
  { value: '48_hours', label: '48 Hours', description: 'Bids accepted for 2 days' },
  { value: '7_days', label: '7 Days', description: 'Bids accepted for 1 week' },
];

export default function PostJobScreen() {
  const router = useRouter();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [trade, setTrade] = useState<Trade>('plumbing');
  const [street, setStreet] = useState('');
  const [city, setCity] = useState('');
  const [state, setState] = useState('GA');
  const [zip, setZip] = useState('');
  const [loading, setLoading] = useState(false);
  const [media, setMedia] = useState<string[]>([]);
  const [biddingTimeLimit, setBiddingTimeLimit] = useState('24_hours');

  const pickImage = async () => {
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    
    if (status !== 'granted') {
      Alert.alert('Permission Required', 'Please grant camera roll permissions');
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      quality: 0.8,
    });

    if (!result.canceled && result.assets[0]) {
      setMedia([...media, result.assets[0].uri]);
    }
  };

  const validateZip = () => {
    return ALLOWED_SERVICE_ZIPS.includes(zip);
  };

  const handleSubmit = async () => {
    if (!title || !description || !street || !zip) {
      Alert.alert('Error', 'Please fill in all required fields');
      return;
    }

    if (!validateZip()) {
      Alert.alert(
        'Invalid Location',
        'Jobs can only be posted in the approved service area. Please check your ZIP code.'
      );
      return;
    }

    setLoading(true);
    try {
      // Create job
      const jobData = {
        title,
        description,
        trade,
        address: {
          street,
          city,
          state,
          zip,
        },
        bidding_time_limit: biddingTimeLimit,
      };

      const response = await api.createJob(jobData);
      console.log('Job created:', response);

      // Upload media if any
      if (media.length > 0) {
        for (const uri of media) {
          await api.uploadJobMedia(response.id, uri);
        }
      }

      Alert.alert(
        'Success',
        'Job posted successfully! You can now create a bid room.',
        [
          {
            text: 'OK',
            onPress: () => {
              // Clear form
              setTitle('');
              setDescription('');
              setStreet('');
              setZip('');
              setMedia([]);
              setBiddingTimeLimit('24_hours');
              // Navigate to home
              router.push('/(tabs)/home');
            },
          },
        ]
      );
    } catch (error: any) {
      console.error('Failed to create job:', error);
      Alert.alert('Error', error.message || 'Failed to post job');
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Post a Job</Text>
        <Text style={styles.headerSubtitle}>Get bids from local contractors</Text>
      </View>

      <ScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Select Trade</Text>
          <View style={styles.tradeGrid}>
            {TRADES.map((t) => (
              <TouchableOpacity
                key={t.value}
                style={[
                  styles.tradeButton,
                  trade === t.value && styles.tradeButtonActive,
                ]}
                onPress={() => setTrade(t.value)}
              >
                <Text style={styles.tradeIcon}>{t.icon}</Text>
                <Text
                  style={[
                    styles.tradeLabel,
                    trade === t.value && styles.tradeLabelActive,
                  ]}
                >
                  {t.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Job Details</Text>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Title *</Text>
            <TextInput
              style={styles.input}
              value={title}
              onChangeText={setTitle}
              placeholder="e.g., Fix leaking faucet"
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Description *</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={description}
              onChangeText={setDescription}
              placeholder="Describe the job in detail..."
              multiline
              numberOfLines={4}
              textAlignVertical="top"
            />
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Location (Approved Service Area)</Text>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Street Address *</Text>
            <TextInput
              style={styles.input}
              value={street}
              onChangeText={setStreet}
              placeholder="123 Main Street"
            />
          </View>

          <View style={styles.row}>
            <View style={[styles.inputGroup, { flex: 2 }]}>
              <Text style={styles.label}>City *</Text>
              <TextInput
                style={styles.input}
                value={city}
                onChangeText={setCity}
                placeholder="Enter city"
              />
            </View>
            <View style={[styles.inputGroup, { flex: 1 }]}>
              <Text style={styles.label}>State *</Text>
              <TextInput
                style={styles.input}
                value={state}
                onChangeText={setState}
                placeholder="GA"
                maxLength={2}
              />
            </View>
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>ZIP Code *</Text>
            <TextInput
              style={styles.input}
              value={zip}
              onChangeText={setZip}
              placeholder="30701"
              keyboardType="number-pad"
              maxLength={5}
            />
            <Text style={styles.hint}>Approved service area ZIP codes only</Text>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Bidding Window</Text>
          <Text style={styles.sectionDescription}>
            Set how long contractors can submit bids for this job
          </Text>
          <View style={styles.timeLimitGrid}>
            {BIDDING_TIME_LIMITS.map((option) => (
              <TouchableOpacity
                key={option.value}
                style={[
                  styles.timeLimitButton,
                  biddingTimeLimit === option.value && styles.timeLimitButtonActive,
                ]}
                onPress={() => setBiddingTimeLimit(option.value)}
              >
                <Text
                  style={[
                    styles.timeLimitLabel,
                    biddingTimeLimit === option.value && styles.timeLimitLabelActive,
                  ]}
                >
                  {option.label}
                </Text>
                <Text
                  style={[
                    styles.timeLimitDesc,
                    biddingTimeLimit === option.value && styles.timeLimitDescActive,
                  ]}
                >
                  {option.description}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Photos (Optional)</Text>
          <TouchableOpacity style={styles.addPhotoButton} onPress={pickImage}>
            <Ionicons name="camera-outline" size={24} color="#007AFF" />
            <Text style={styles.addPhotoText}>Add Photos</Text>
          </TouchableOpacity>
          {media.length > 0 && (
            <Text style={styles.mediaCount}>
              {media.length} {media.length === 1 ? 'photo' : 'photos'} added
            </Text>
          )}
        </View>

        <TouchableOpacity
          style={[styles.submitButton, loading && styles.submitButtonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFF" />
          ) : (
            <Text style={styles.submitButtonText}>Post Job</Text>
          )}
        </TouchableOpacity>
      </ScrollView>
    </KeyboardAvoidingView>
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
    marginBottom: 4,
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#666',
  },
  content: {
    padding: 20,
    paddingBottom: 40,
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
  sectionDescription: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
    marginTop: -8,
  },
  tradeGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  tradeButton: {
    flex: 1,
    backgroundColor: '#FFF',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    gap: 8,
    borderWidth: 2,
    borderColor: '#E5E5E5',
  },
  tradeButtonActive: {
    borderColor: '#007AFF',
    backgroundColor: '#F0F8FF',
  },
  tradeIcon: {
    fontSize: 32,
  },
  tradeLabel: {
    fontSize: 12,
    color: '#666',
    textAlign: 'center',
  },
  tradeLabelActive: {
    color: '#007AFF',
    fontWeight: '600',
  },
  inputGroup: {
    marginBottom: 16,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#FFF',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 12,
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#E5E5E5',
  },
  textArea: {
    minHeight: 100,
    paddingTop: 12,
  },
  row: {
    flexDirection: 'row',
    gap: 12,
  },
  hint: {
    fontSize: 12,
    color: '#999',
    marginTop: 4,
  },
  addPhotoButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: '#FFF',
    borderRadius: 8,
    padding: 16,
    borderWidth: 2,
    borderColor: '#007AFF',
    borderStyle: 'dashed',
  },
  addPhotoText: {
    fontSize: 16,
    color: '#007AFF',
    fontWeight: '600',
  },
  mediaCount: {
    fontSize: 14,
    color: '#666',
    marginTop: 8,
  },
  submitButton: {
    height: 56,
    backgroundColor: '#007AFF',
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 20,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: '#FFF',
    fontSize: 18,
    fontWeight: '600',
  },
  timeLimitGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
  },
  timeLimitButton: {
    width: '48%',
    backgroundColor: '#FFF',
    borderRadius: 10,
    padding: 12,
    borderWidth: 2,
    borderColor: '#E5E5E5',
  },
  timeLimitButtonActive: {
    borderColor: '#007AFF',
    backgroundColor: '#F0F8FF',
  },
  timeLimitLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 4,
  },
  timeLimitLabelActive: {
    color: '#007AFF',
  },
  timeLimitDesc: {
    fontSize: 12,
    color: '#999',
  },
  timeLimitDescActive: {
    color: '#007AFF',
  },
});
