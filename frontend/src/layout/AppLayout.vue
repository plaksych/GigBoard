<template>
  <el-container class="layout-container">
    <!-- Сайдбар с навигационным меню -->
    <el-aside width="240px" class="aside">
      <div class="logo">
        <el-icon class="logo-icon"><Platform /></el-icon>
        <span>GigBoard</span>
      </div>
      
      <el-menu
        :default-active="activeMenu"
        class="el-menu-vertical"
        background-color="#1e3c72"
        text-color="#c0c4cc"
        active-text-color="#ffffff"
        router
      >
        <el-menu-item index="/">
          <el-icon><Odometer /></el-icon>
          <span>Дашборд</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'manager'])" index="/events">
          <el-icon><Calendar /></el-icon>
          <span>Мероприятия</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'manager'])" index="/artists">
          <el-icon><User /></el-icon>
          <span>Артисты</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'manager', 'tech_director'])" index="/bookings">
          <el-icon><Checked /></el-icon>
          <span>Бронирования</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'cashier'])" index="/tickets">
          <el-icon><Ticket /></el-icon>
          <span>Билеты</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'tech_director'])" index="/equipment">
          <el-icon><Tools /></el-icon>
          <span>Оборудование</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer', 'tech_director'])" index="/staff">
          <el-icon><Avatar /></el-icon>
          <span>Персонал</span>
        </el-menu-item>
        
        <el-menu-item v-if="hasRole(['organizer'])" index="/reports">
          <el-icon><TrendCharts /></el-icon>
          <span>Отчеты</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    
    <el-container>
      <!-- Шапка -->
      <el-header class="header">
        <div class="header-left">
          <h3>Система управления концертной площадкой</h3>
        </div>
        <div class="header-right">
          <el-dropdown trigger="click" @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" class="user-avatar">{{ username[0]?.toUpperCase() }}</el-avatar>
              <span class="username">{{ username }} ({{ roleText }})</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">Выйти</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      
      <!-- Основное содержимое -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const username = computed(() => localStorage.getItem('username') || 'Пользователь')
const userRole = computed(() => localStorage.getItem('user_role') || '')

const activeMenu = computed(() => route.path)

const roleText = computed(() => {
  const roles = {
    organizer: 'Организатор',
    manager: 'Менеджер',
    cashier: 'Кассир',
    tech_director: 'Тех. директор'
  }
  return roles[userRole.value] || 'Гость'
})

const hasRole = (allowedRoles) => {
  return allowedRoles.includes(userRole.value)
}

const handleCommand = (command) => {
  if (command === 'logout') {
    localStorage.removeItem('access_token')
    localStorage.removeItem('user_role')
    localStorage.removeItem('username')
    router.push('/login')
  }
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.aside {
  background-color: #1e3c72;
  color: #fff;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  color: #fff;
}

.logo-icon {
  margin-right: 8px;
  font-size: 24px;
}

.el-menu-vertical {
  border-right: none;
  flex: 1;
}

.header {
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  height: 60px;
}

.header-left h3 {
  margin: 0;
  font-weight: 500;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  color: #606266;
}

.user-avatar {
  background-color: #409eff;
  margin-right: 8px;
}

.username {
  margin-right: 5px;
  font-size: 14px;
}

.main-content {
  background-color: #f5f7fa;
  padding: 20px;
}
</style>
