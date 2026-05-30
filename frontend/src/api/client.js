import axios from 'axios'

const client = axios.create({
  baseURL: 'http://localhost:8000'
})

// Добавляем перехватчик запросов для вставки токена авторизации
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
}, (error) => {
  return Promise.reject(error)
})

// Добавляем перехватчик ответов для обработки ошибок аутентификации (401)
client.interceptors.response.use((response) => {
  return response
}, (error) => {
  if (error.response && error.response.status === 401) {
    // Если токен просрочен или неверен, очищаем локальное хранилище и редиректем на логин
    localStorage.removeItem('access_token')
    localStorage.removeItem('user_role')
    localStorage.removeItem('username')
    window.location.href = '/login'
  }
  return Promise.reject(error)
})

export default client
