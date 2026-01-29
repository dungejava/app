import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, Image, TouchableOpacity, Alert, ActivityIndicator, TextInput } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { useAuth } from '../contexts/AuthContext';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.backendUrl || process.env.EXPO_PUBLIC_BACKEND_URL || '';

export default function TaskDetailScreen() {
  const router = useRouter();
  const params = useLocalSearchParams();
  const { sessionToken } = useAuth();
  const [task, setTask] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [editedTitle, setEditedTitle] = useState('');
  const [editedSubject, setEditedSubject] = useState('');
  const [editedDescription, setEditedDescription] = useState('');

  useEffect(() => {
    fetchTask();
  }, []);

  const fetchTask = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${BACKEND_URL}/api/tasks/${params.id}`, {
        headers: {
          'Authorization': `Bearer ${sessionToken}`
        }
      });

      if (response.ok) {
        const data = await response.json();
        setTask(data);
        setEditedTitle(data.title);
        setEditedSubject(data.subject);
        setEditedDescription(data.description || '');
      }
    } catch (error) {
      console.error('Error fetching task:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = () => {
    Alert.alert(
      'Confirmar eliminación',
      '¿Estás seguro de que deseas eliminar esta tarea?',
      [
        { text: 'Cancelar', style: 'cancel' },
        {
          text: 'Eliminar',
          style: 'destructive',
          onPress: async () => {
            try {
              setDeleting(true);
              const response = await fetch(`${BACKEND_URL}/api/tasks/${params.id}`, {
                method: 'DELETE',
                headers: {
                  'Authorization': `Bearer ${sessionToken}`
                }
              });

              if (response.ok) {
                Alert.alert('Éxito', 'Tarea eliminada', [
                  { text: 'OK', onPress: () => router.back() }
                ]);
              } else {
                const error = await response.json();
                Alert.alert('Error', error.detail || 'No se pudo eliminar la tarea');
              }
            } catch (error) {
              Alert.alert('Error', 'Error al eliminar la tarea');
            } finally {
              setDeleting(false);
            }
          }
        }
      ]
    );
  };

  const handleSaveEdit = async () => {
    try {
      setEditing(true);
      const response = await fetch(`${BACKEND_URL}/api/tasks/${params.id}`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${sessionToken}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          title: editedTitle,
          subject: editedSubject,
          description: editedDescription
        })
      });

      if (response.ok) {
        const updated = await response.json();
        setTask(updated);
        setEditMode(false);
        Alert.alert('Éxito', 'Tarea actualizada correctamente');
      } else {
        const error = await response.json();
        Alert.alert('Error', error.detail || 'No se pudo actualizar la tarea');
      }
    } catch (error) {
      Alert.alert('Error', 'Error al actualizar la tarea');
    } finally {
      setEditing(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#6366f1" />
      </View>
    );
  }

  if (!task) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.errorContainer}>
          <Ionicons name="alert-circle" size={64} color="#ef4444" />
          <Text style={styles.errorText}>Tarea no encontrada</Text>
          <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
            <Text style={styles.backButtonText}>Volver</Text>
          </TouchableOpacity>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.headerButton}>
          <Ionicons name="arrow-back" size={24} color="#6366f1" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Detalle de Tarea</Text>
        <View style={styles.headerButtons}>
          {!editMode && (
            <TouchableOpacity onPress={() => setEditMode(true)} style={styles.headerButton}>
              <Ionicons name="pencil" size={24} color="#6366f1" />
            </TouchableOpacity>
          )}
          <TouchableOpacity onPress={handleDelete} disabled={deleting} style={styles.headerButton}>
            {deleting ? (
              <ActivityIndicator size="small" color="#ef4444" />
            ) : (
              <Ionicons name="trash" size={24} color="#ef4444" />
            )}
          </TouchableOpacity>
        </View>
      </View>

      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        {editMode ? (
          <View style={styles.editContainer}>
            <View style={styles.inputGroup}>
              <Text style={styles.inputLabel}>Título</Text>
              <TextInput
                style={styles.input}
                value={editedTitle}
                onChangeText={setEditedTitle}
              />
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.inputLabel}>Materia</Text>
              <TextInput
                style={styles.input}
                value={editedSubject}
                onChangeText={setEditedSubject}
              />
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.inputLabel}>Descripción</Text>
              <TextInput
                style={[styles.input, styles.textArea]}
                value={editedDescription}
                onChangeText={setEditedDescription}
                multiline
                numberOfLines={4}
              />
            </View>

            <View style={styles.editButtons}>
              <TouchableOpacity 
                style={[styles.button, styles.cancelButton]} 
                onPress={() => {
                  setEditMode(false);
                  setEditedTitle(task.title);
                  setEditedSubject(task.subject);
                  setEditedDescription(task.description || '');
                }}
              >
                <Text style={styles.cancelButtonText}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity 
                style={[styles.button, styles.saveButton]} 
                onPress={handleSaveEdit}
                disabled={editing}
              >
                {editing ? (
                  <ActivityIndicator color="#fff" />
                ) : (
                  <Text style={styles.saveButtonText}>Guardar</Text>
                )}
              </TouchableOpacity>
            </View>
          </View>
        ) : (
          <>
            <View style={styles.infoCard}>
              <View style={styles.titleSection}>
                <Text style={styles.title}>{task.title}</Text>
                <View style={styles.subjectBadge}>
                  <Text style={styles.subjectText}>{task.subject}</Text>
                </View>
              </View>

              {task.description && (
                <Text style={styles.description}>{task.description}</Text>
              )}

              <View style={styles.metaInfo}>
                <View style={styles.metaItem}>
                  <Ionicons name="person-circle" size={20} color="#6b7280" />
                  <Text style={styles.metaText}>{task.sender_name}</Text>
                </View>
                <View style={styles.metaItem}>
                  <Ionicons name="calendar" size={20} color="#6b7280" />
                  <Text style={styles.metaText}>
                    {new Date(task.created_at).toLocaleDateString('es-ES')}
                  </Text>
                </View>
              </View>
            </View>

            {task.images && task.images.length > 0 && (
              <View style={styles.imagesSection}>
                <Text style={styles.sectionTitle}>Imágenes Escaneadas</Text>
                {task.images.map((img: any, index: number) => (
                  <Image
                    key={index}
                    source={{ uri: `data:image/jpeg;base64,${img.original_base64}` }}
                    style={styles.taskImage}
                    resizeMode="contain"
                  />
                ))}
              </View>
            )}

            {task.ai_review && (
              <View style={styles.aiSection}>
                <View style={styles.aiHeader}>
                  <Ionicons name="sparkles" size={24} color="#6366f1" />
                  <Text style={styles.aiTitle}>Análisis con IA</Text>
                </View>
                
                <View style={styles.aiContent}>
                  <Text style={styles.aiSubtitle}>Texto Extraído:</Text>
                  <Text style={styles.aiText}>{task.ai_review.clarified_text}</Text>
                </View>

                {task.ai_review.suggestions && task.ai_review.suggestions.length > 0 && (
                  <View style={styles.suggestionsContainer}>
                    <Text style={styles.aiSubtitle}>Sugerencias:</Text>
                    {task.ai_review.suggestions.map((suggestion: string, idx: number) => (
                      <View key={idx} style={styles.suggestionItem}>
                        <Ionicons name="checkmark-circle" size={18} color="#10b981" />
                        <Text style={styles.suggestionText}>{suggestion}</Text>
                      </View>
                    ))}
                  </View>
                )}
              </View>
            )}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f8f9fa',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  errorText: {
    fontSize: 18,
    color: '#ef4444',
    marginTop: 16,
    marginBottom: 24,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#e5e7eb',
  },
  headerButton: {
    padding: 8,
  },
  headerButtons: {
    flexDirection: 'row',
    gap: 8,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1f2937',
  },
  content: {
    flex: 1,
  },
  infoCard: {
    backgroundColor: '#fff',
    padding: 20,
    margin: 16,
    borderRadius: 12,
  },
  titleSection: {
    marginBottom: 16,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1f2937',
    marginBottom: 12,
  },
  subjectBadge: {
    backgroundColor: '#eef2ff',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 12,
    alignSelf: 'flex-start',
  },
  subjectText: {
    fontSize: 14,
    color: '#6366f1',
    fontWeight: '600',
  },
  description: {
    fontSize: 16,
    color: '#4b5563',
    lineHeight: 24,
    marginBottom: 16,
  },
  metaInfo: {
    flexDirection: 'row',
    gap: 16,
  },
  metaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  metaText: {
    fontSize: 14,
    color: '#6b7280',
  },
  imagesSection: {
    backgroundColor: '#fff',
    padding: 20,
    margin: 16,
    marginTop: 0,
    borderRadius: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1f2937',
    marginBottom: 16,
  },
  taskImage: {
    width: '100%',
    height: 300,
    borderRadius: 8,
    marginBottom: 12,
    backgroundColor: '#f3f4f6',
  },
  aiSection: {
    backgroundColor: '#fff',
    padding: 20,
    margin: 16,
    marginTop: 0,
    borderRadius: 12,
  },
  aiHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
    gap: 8,
  },
  aiTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#6366f1',
  },
  aiContent: {
    marginBottom: 16,
  },
  aiSubtitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#374151',
    marginBottom: 8,
  },
  aiText: {
    fontSize: 15,
    color: '#4b5563',
    lineHeight: 22,
  },
  suggestionsContainer: {
    marginTop: 12,
  },
  suggestionItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 8,
    gap: 8,
  },
  suggestionText: {
    flex: 1,
    fontSize: 14,
    color: '#6b7280',
    lineHeight: 20,
  },
  backButton: {
    backgroundColor: '#6366f1',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  backButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  editContainer: {
    padding: 16,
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
  editButtons: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 8,
  },
  button: {
    flex: 1,
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  cancelButton: {
    backgroundColor: '#f3f4f6',
  },
  cancelButtonText: {
    color: '#4b5563',
    fontSize: 16,
    fontWeight: '600',
  },
  saveButton: {
    backgroundColor: '#6366f1',
  },
  saveButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});
