<template>
  <div class="login-container">
    <el-card class="login-card">
      <template #header>
        <div class="card-header">
          <h2>GigBoard</h2>
          <p>Вход в систему управления концертами</p>
        </div>
      </template>
      
      <el-form :model="form" :rules="rules" ref="loginFormRef" label-position="top">
        <el-form-item label="Имя пользователя" prop="username">
          <el-input v-model="form.username" placeholder="Введите имя пользователя" @keyup.enter="handleLogin">
            <template #prefix>
              <el-icon><User /></el-icon>
            </template>
          </el-input>
        </el-form-item>
        
        <el-form-item label="Пароль" prop="password">
          <el-input v-model="form.password" type="password" placeholder="Введите пароль" show-password @keyup.enter="handleLogin">
            <template #prefix>
              <el-icon><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        
        <el-button type="primary" class="login-btn" :loading="loading" @click="handleLogin">
          Войти
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import client from '../api/client'

const router = useRouter()
const loginFormRef = ref(null)
const loading = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: 'Пожалуйста, введите имя пользователя', trigger: 'blur' }],
  password: [{ required: true, message: 'Пожалуйста, введите пароль', trigger: 'blur' }]
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const response = await client.post('/api/auth/login', {
          username: form.username,
          password: form.password
        })
        
        localStorage.setItem('access_token', response.data.access_token)
        localStorage.setItem('user_role', response.data.role)
        localStorage.setItem('username', response.data.username)
        
        ElMessage.success('Успешный вход в систему!')
        router.push('/')
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || error.message || 'Ошибка авторизации')
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
}

.login-card {
  width: 420px;
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}

.card-header {
  text-align: center;
}

.card-header h2 {
  margin: 0;
  font-size: 28px;
  color: #1e3c72;
  font-weight: 700;
}

.card-header p {
  margin: 5px 0 0 0;
  color: #909399;
  font-size: 14px;
}


.login-btn {
  width: 100%;
  padding: 12px 0;
  font-size: 16px;
  border-radius: 6px;
  background-color: #1e3c72;
  border-color: #1e3c72;
}

.login-btn:hover {
  background-color: #2a5298;
  border-color: #2a5298;
}
</style>
