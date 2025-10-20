# 📚 Deberes Compartidos - App de Tareas Escolares

Una aplicación móvil moderna para iOS y Android que permite a estudiantes compartir y gestionar tareas escolares con la ayuda de Inteligencia Artificial.

## ✨ Características Principales

### 🔐 Autenticación
- Login seguro con Google OAuth (via Emergent Auth)
- Gestión automática de sesiones
- Perfil de usuario personalizado

### 📸 Escáner Inteligente
- Captura de fotos con la cámara
- Importación desde galería
- Soporte para múltiples imágenes por tarea
- Detección automática de documentos

### 🤖 IA para Revisar Tareas
- **GPT-5 de OpenAI** procesa las imágenes
- Extracción de texto manuscrito y impreso
- Clarificación automática de escritura difícil
- Sugerencias para mejorar la presentación
- Análisis en español

### 📱 Funcionalidades Sociales
- Comparte tareas con compañeros
- Feed público de tareas compartidas
- Filtros por materia escolar
- Visualización de tareas propias

### 🏆 Sistema de Ranking
- Clasificación por tareas compartidas
- Gamificación para fomentar la colaboración
- Perfil destacado del usuario

### 📊 Estadísticas
- Contador de tareas enviadas
- Contador de tareas recibidas
- Historial completo de actividad

## 🛠️ Tecnologías Utilizadas

### Frontend (Mobile)
- **Expo** - Framework React Native
- **React Native** - UI nativa para iOS y Android
- **Expo Router** - Navegación basada en archivos
- **TypeScript** - Tipado estático
- **AsyncStorage** - Almacenamiento local
- **Expo Camera & Image Picker** - Captura de imágenes

### Backend
- **FastAPI** - Framework Python moderno
- **MongoDB** - Base de datos NoSQL
- **Motor** - Driver async de MongoDB
- **emergentintegrations** - Integración con GPT-5
- **Pydantic** - Validación de datos

### Inteligencia Artificial
- **GPT-5** (OpenAI) - Análisis de texto e imágenes
- **Emergent LLM Key** - Clave universal para IA

## 📋 Estructura de la Base de Datos

### Colección: users
```javascript
{
  _id: ObjectId,
  id: String,
  email: String,
  name: String,
  picture: String (URL),
  sent_tasks_count: Number,
  received_tasks_count: Number,
  created_at: DateTime
}
```

### Colección: tasks
```javascript
{
  _id: ObjectId,
  id: String (UUID),
  title: String,
  subject: String,
  description: String (opcional),
  sender_id: String,
  sender_name: String,
  images: [
    {
      original_base64: String,
      processed_base64: String
    }
  ],
  ai_review: {
    extracted_text: String,
    clarified_text: String,
    confidence_score: Float,
    suggestions: [String]
  },
  pdf_base64: String (opcional),
  status: String (pending/completed/verified),
  created_at: DateTime,
  updated_at: DateTime
}
```

### Colección: sessions
```javascript
{
  _id: ObjectId,
  session_token: String,
  user_id: String,
  expires_at: DateTime,
  created_at: DateTime
}
```

## 🔌 Endpoints API

### Autenticación
- `POST /api/auth/session` - Crear sesión desde Emergent Auth
- `GET /api/auth/me` - Obtener usuario actual
- `POST /api/auth/logout` - Cerrar sesión

### Tareas
- `POST /api/tasks/process-images` - Procesar imágenes con IA
- `POST /api/tasks/create` - Crear nueva tarea
- `GET /api/tasks/my-tasks` - Obtener tareas propias
- `GET /api/tasks/feed?subject={materia}` - Feed público de tareas
- `GET /api/tasks/{task_id}` - Obtener tarea específica

### Ranking
- `GET /api/users/ranking` - Top 50 usuarios por tareas compartidas

## 🎨 Diseño UI/UX

### Navegación Principal (Tabs)
1. **Inicio** - Feed de tareas compartidas
2. **Escanear** - Captura y sube nuevas tareas
3. **Mis Tareas** - Historial personal
4. **Ranking** - Clasificación de usuarios
5. **Perfil** - Configuración y estadísticas

### Materias Disponibles
- Matemáticas
- Lengua
- Inglés
- Ciencias
- Historia
- Física

### Paleta de Colores
- Primario: #6366f1 (Indigo)
- Fondo: #f8f9fa (Gris claro)
- Texto: #1f2937 (Gris oscuro)
- Éxito: #10b981 (Verde)
- Error: #ef4444 (Rojo)

## 🚀 Flujo de Usuario

1. **Login**: Usuario se autentica con Google
2. **Explorar**: Ve el feed de tareas compartidas
3. **Escanear**: Toma fotos de su tarea
4. **IA Procesa**: GPT-5 extrae y clarifica el texto
5. **Compartir**: Publica la tarea para compañeros
6. **Ranking**: Gana puntos por compartir
7. **Perfil**: Revisa estadísticas personales

## 🔒 Seguridad

- Sesiones con expiración de 7 días
- Tokens almacenados de forma segura
- Autenticación en cada request
- Validación de datos con Pydantic
- CORS configurado correctamente

## 📦 Almacenamiento de Imágenes

Las imágenes se almacenan en formato **base64** directamente en MongoDB:
- Formato: `data:image/jpeg;base64,{string}`
- Optimización: Compresión al 80% de calidad
- Compatibilidad: Funciona en iOS y Android

## 🎯 Casos de Uso

1. **Estudiante A** tiene dudas sobre un ejercicio → escanea y comparte
2. **Estudiante B** busca tareas de Matemáticas → filtra y encuentra
3. **Estudiante C** quiere mejorar su ranking → comparte más tareas
4. **Grupo de estudio** comparte todas sus tareas para ayudarse mutuamente

## 🔮 Mejoras Futuras (Próximas Versiones)

- [ ] Exportación a PDF de tareas procesadas
- [ ] Chat entre usuarios
- [ ] Notificaciones push
- [ ] Guardado de tareas favoritas
- [ ] Búsqueda avanzada por palabras clave
- [ ] Modo offline con sincronización
- [ ] Soporte para Gemini 2.5 Pro (segunda IA)
- [ ] Escáner avanzado con detección de bordes
- [ ] Mejora automática de imágenes (contraste, brillo)

## 📱 Compatibilidad

- **iOS**: 13.0+
- **Android**: 5.0+ (API 21)
- **Expo Go**: Totalmente compatible
- **Expo Dev Build**: Recomendado para producción

## 🌐 Variables de Entorno

### Backend (.env)
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=homework_app
EMERGENT_LLM_KEY=sk-emergent-***
```

### Frontend (.env)
```
EXPO_PUBLIC_BACKEND_URL=https://xxx.preview.emergentagent.com
EXPO_PACKAGER_PROXY_URL=xxx
EXPO_PACKAGER_HOSTNAME=xxx
```

## 👨‍💻 Desarrollo

### Ejecutar Backend
```bash
cd /app/backend
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

### Ejecutar Frontend
```bash
cd /app/frontend
expo start --tunnel
```

## 📄 Licencia

Proyecto educativo - Uso libre para estudiantes

---

**Desarrollado con ❤️ para facilitar el aprendizaje colaborativo**
