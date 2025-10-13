import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Image, ScrollView, TextInput, Alert, ActivityIndicator } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { useAuth } from '../../contexts/AuthContext';
import { useRouter } from 'expo-router';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.backendUrl || process.env.EXPO_PUBLIC_BACKEND_URL || '';

export default function ScanScreen() {
  const { sessionToken, refreshUser } = useAuth();
  const router = useRouter();
  const [images, setImages] = useState<string[]>([]);
  const [title, setTitle] = useState('');
  const [subject, setSubject] = useState('Matemáticas');
  const [description, setDescription] = useState('');
  const [processing, setProcessing] = useState(false);

  const subjects = ['Matemáticas', 'Lengua', 'Inglés', 'Ciencias', 'Historia', 'Física'];

  const requestPermissions = async () => {
    const cameraStatus = await ImagePicker.requestCameraPermissionsAsync();
    const mediaStatus = await ImagePicker.requestMediaLibraryPermissionsAsync();
    
    if (cameraStatus.status !== 'granted' || mediaStatus.status !== 'granted') {
      Alert.alert('Permisos necesarios', 'Se necesitan permisos de cámara y galería para escanear tareas.');
      return false;
    }
    return true;
  };

  const takePhoto = async () => {
    const hasPermission = await requestPermissions();
    if (!hasPermission) return;

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      quality: 0.8,
      base64: true,
    });

    if (!result.canceled && result.assets[0].base64) {
      setImages([...images, result.assets[0].base64]);
    }
  };

  const pickImage = async () => {
    const hasPermission = await requestPermissions();
    if (!hasPermission) return;

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsMultipleSelection: true,
      quality: 0.8,
      base64: true,
    });

    if (!result.canceled) {
      const base64Images = result.assets
        .map(asset => asset.base64)
        .filter(img => img !== undefined) as string[];
      setImages([...images, ...base64Images]);
    }
  };

  const removeImage = (index: number) => {
    setImages(images.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    if (!title.trim()) {
      Alert.alert('Error', 'Por favor ingresa un título para la tarea');
      return;
    }

    if (images.length === 0) {
      Alert.alert('Error', 'Por favor añade al menos una imagen de la tarea');
      return;
    }

    try {
      setProcessing(true);

      const response = await fetch(`${BACKEND_URL}/api/tasks/create`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${sessionToken}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          title,
          subject,
          description,
          images_base64: images
        })
      });

      if (response.ok) {
        Alert.alert('¡Éxito!', 'Tarea compartida correctamente', [
          {
            text: 'OK',
            onPress: () => {
              setImages([]);
              setTitle('');
              setDescription('');
              refreshUser();
              router.replace('/(tabs)/my-tasks');
            }
          }
        ]);
      } else {
        const error = await response.json();
        Alert.alert('Error', error.detail || 'No se pudo compartir la tarea');
      }
    } catch (error) {
      console.error('Error creating task:', error);
      Alert.alert('Error', 'Ocurrió un error al compartir la tarea');
    } finally {
      setProcessing(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Escanear Tarea</Text>
        <Text style={styles.headerSubtitle}>Captura y comparte con compañeros</Text>
      </View>

      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        {/* Image capture section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Imágenes</Text>
          <View style={styles.imageGrid}>
            {images.map((img, index) => (
              <View key={index} style={styles.imageContainer}>
                <Image
                  source={{ uri: `data:image/jpeg;base64,${img}` }}
                  style={styles.previewImage}
                />
                <TouchableOpacity
                  style={styles.removeButton}
                  onPress={() => removeImage(index)}
                >
                  <Ionicons name="close-circle" size={24} color="#ef4444" />
                </TouchableOpacity>
              </View>
            ))}
          </View>
          
          <View style={styles.captureButtons}>
            <TouchableOpacity style={styles.captureButton} onPress={takePhoto}>
              <Ionicons name="camera" size={24} color="#fff" />
              <Text style={styles.captureButtonText}>Cámara</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.captureButton, styles.galleryButton]} onPress={pickImage}>
              <Ionicons name="images" size={24} color="#6366f1" />
              <Text style={[styles.captureButtonText, styles.galleryButtonText]}>Galería</Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Task info section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Información de la Tarea</Text>
          
          <View style={styles.inputGroup}>
            <Text style={styles.inputLabel}>Título *</Text>
            <TextInput
              style={styles.input}
              placeholder="Ej: Ejercicios de álgebra página 45"
              value={title}
              onChangeText={setTitle}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.inputLabel}>Materia *</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <View style={styles.subjectChips}>
                {subjects.map((subj) => (
                  <TouchableOpacity
                    key={subj}
                    style={[
                      styles.subjectChip,
                      subject === subj && styles.subjectChipActive
                    ]}
                    onPress={() => setSubject(subj)}
                  >
                    <Text
                      style={[
                        styles.subjectChipText,
                        subject === subj && styles.subjectChipTextActive
                      ]}
                    >
                      {subj}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </ScrollView>
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.inputLabel}>Descripción (opcional)</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Agrega notas adicionales..."
              value={description}
              onChangeText={setDescription}
              multiline
              numberOfLines={4}
            />
          </View>
        </View>

        <TouchableOpacity 
          style={[styles.submitButton, processing && styles.submitButtonDisabled]}
          onPress={handleSubmit}
          disabled={processing}
        >
          {processing ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <>
              <Ionicons name="cloud-upload" size={24} color="#fff" />
              <Text style={styles.submitButtonText}>Compartir Tarea</Text>
            </>
          )}
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f8f9fa',
  },
  header: {
    padding: 16,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#e5e7eb',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1f2937',
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#6b7280',
    marginTop: 4,
  },
  content: {
    flex: 1,
  },
  section: {
    padding: 16,
    marginBottom: 8,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1f2937',
    marginBottom: 16,
  },
  imageGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 16,
  },
  imageContainer: {
    width: '31%',
    aspectRatio: 1,
    marginRight: '2.5%',
    marginBottom: 8,
    borderRadius: 8,
    overflow: 'hidden',
    position: 'relative',
  },
  previewImage: {
    width: '100%',
    height: '100%',
    backgroundColor: '#f3f4f6',
  },
  removeButton: {
    position: 'absolute',
    top: 4,
    right: 4,
    backgroundColor: '#fff',
    borderRadius: 12,
  },
  captureButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  captureButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#6366f1',
    padding: 16,
    borderRadius: 12,
    gap: 8,
  },
  galleryButton: {
    backgroundColor: '#eef2ff',
  },
  captureButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  galleryButtonText: {
    color: '#6366f1',
  },
  inputGroup: {
    marginBottom: 16,
  },
  inputLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#374151',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    color: '#1f2937',
  },
  textArea: {
    height: 100,
    textAlignVertical: 'top',
  },
  subjectChips: {
    flexDirection: 'row',
  },
  subjectChip: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 20,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#e5e7eb',
    marginRight: 8,
  },
  subjectChipActive: {
    backgroundColor: '#6366f1',
    borderColor: '#6366f1',
  },
  subjectChipText: {
    fontSize: 14,
    color: '#4b5563',
    fontWeight: '500',
  },
  subjectChipTextActive: {
    color: '#fff',
  },
  submitButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#6366f1',
    margin: 16,
    padding: 16,
    borderRadius: 12,
    gap: 8,
  },
  submitButtonDisabled: {
    backgroundColor: '#9ca3af',
  },
  submitButtonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
});