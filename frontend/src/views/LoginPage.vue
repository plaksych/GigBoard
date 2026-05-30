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
          <el-input v-model="form.username" placeholder="Введите имя пользователя">
            <template #prefix>
              <el-icon><User /></el-icon>
            </template>
          </el-input>
        </el-form-item>
        
        <el-form-item label="Пароль" prop="password">
          <el-input v-model="form.password" type="password" placeholder="Введите пароль" show-password>
            <template #prefix>
              <el-icon><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <div class="role-tips">
          <p><strong>Тестовые пользователи:</strong></p>
          <ul>
            <li><code>admin</code> (пароль: <code>admin</code>) — Организатор</li>
            <li><code>manager1</code> (пароль: <code>manager</code>) — Менеджер</li>
            <li><code>cashier1</code> (пароль: <code>cashier</code>) — Кассир</li>
            <li><code>tech1</code> (пароль: <code>tech</code>) — Тех. директор</li>
          </ul>
        </div>
        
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
import axios from 'axios'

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
        // В реальном приложении отправляем запрос к API:
        // const response = await axios.post('http://localhost:8000/api/auth/login', {
        //   username: form.username,
        //   password: form.password
        // })
        
        // Для демонстрации каркаса делаем простой мок входа, так как бэкенд еще запускается
        let role = ''
        if (form.username === 'admin' && form.password === 'admin') role = 'organizer'
        else if (form.username === 'manager1' && form.password === 'manager') role = 'manager'
        else if (form.username === 'cashier1' && form.password === 'cashier') role = 'cashier'
        else if (form.username === 'tech1' && form.password === 'tech') role = 'tech_director'
        else {
          throw new Error('Неверное имя пользователя или пароль')
        }
        
        localStorage.setItem('access_token', 'mock-jwt-token')
        localStorage.setItem('user_role', role)
        localStorage.setItem('username', form.username)
        
        ElMessage.success('Успешный вход в систему!')
        router.push('/')
      } catch (error) {
        ElMessage.error(error.message || 'Ошибка авторизации')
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

.role-tips {
  margin-top: 15px;
  margin-bottom: 20px;
  background-color: #f4f4f5;
  padding: 10px 15px;
  border-radius: 6px;
  font-size: 12px;
  color: #606266;
}

.role-tips p {
  margin: 0 0 5px 0;
}

.role-tips ul {
  margin: 0;
  padding-left: 20px;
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
