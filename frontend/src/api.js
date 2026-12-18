import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'https://careerforge-ai-l.onrender.com'

const api = axios.create({
  baseURL: `${API_URL}/api`
})

api.interceptors.request.use(config => {
  const token = localStorage.getItem('cf_token')

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

export default api