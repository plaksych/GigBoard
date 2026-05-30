<template>
  <div class="dashboard-page">
    <h2>Панель мониторинга КП "GigBoard"</h2>
    <p class="subtitle">Сводные показатели деятельности концертной площадки</p>

    <!-- Карточки со статистикой -->
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon events-color">
            <el-icon><Calendar /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">8</span>
            <span class="stat-label">Мероприятий запланировано</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon artists-color">
            <el-icon><User /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">5</span>
            <span class="stat-label">Бронирований в процессе</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon tickets-color">
            <el-icon><Ticket /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">142</span>
            <span class="stat-label">Билетов продано</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon money-color">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">185 400 ₽</span>
            <span class="stat-label">Текущая выручка</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Сетка с дополнительной информацией -->
    <el-row :gutter="20" class="content-row">
      <el-col :span="14">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <span>Предстоящие концерты</span>
              <el-button type="primary" link @click="$router.push('/events')" v-if="['organizer', 'manager'].includes(userRole)">Все мероприятия</el-button>
            </div>
          </template>
          
          <el-table :data="recentEvents" style="width: 100%">
            <el-table-column prop="title" label="Название" />
            <el-table-column prop="date" label="Дата" width="120" />
            <el-table-column prop="venue" label="Площадка" />
            <el-table-column prop="status" label="Статус" width="130">
              <template #default="scope">
                <el-tag :type="getStatusTag(scope.row.status)">
                  {{ getStatusText(scope.row.status) }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="10">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <span>Быстрые действия</span>
            </div>
          </template>
          <div class="quick-actions">
            <el-button 
              v-if="['organizer', 'manager'].includes(userRole)"
              type="primary" 
              icon="Plus" 
              class="action-btn"
              @click="$router.push('/events')"
            >
              Добавить мероприятие
            </el-button>
            <el-button 
              v-if="['organizer', 'cashier'].includes(userRole)"
              type="success" 
              icon="Ticket" 
              class="action-btn"
              @click="$router.push('/tickets')"
            >
              Продать билеты
            </el-button>
            <el-button 
              v-if="['organizer'].includes(userRole)"
              type="warning" 
              icon="Document" 
              class="action-btn"
              @click="$router.push('/reports')"
            >
              Сформировать отчет по выручке
            </el-button>
            <el-button 
              v-if="['organizer', 'tech_director'].includes(userRole)"
              type="info" 
              icon="Tools" 
              class="action-btn"
              @click="$router.push('/equipment')"
            >
              Учет оборудования
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const userRole = computed(() => localStorage.getItem('user_role') || '')

const recentEvents = ref([
  { title: 'Рок-Концерт группы Эхо', date: '05.06.2026', venue: 'Главный Зал КП', status: 'confirmed' },
  { title: 'DJ Storm Club Set', date: '12.06.2026', venue: 'Главный Зал КП', status: 'planned' },
  { title: 'Вечер инди-музыки (Акустика)', date: '18.06.2026', venue: 'Малая сцена КП', status: 'planned' },
  { title: 'Лекция "История винила"', date: '25.06.2026', venue: 'Малая сцена КП', status: 'draft' }
])

const getStatusTag = (status) => {
  const tags = {
    draft: 'info',
    planned: 'primary',
    confirmed: 'success',
    completed: 'warning',
    cancelled: 'danger'
  }
  return tags[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    draft: 'Черновик',
    planned: 'Запланировано',
    confirmed: 'Подтверждено',
    completed: 'Завершено',
    cancelled: 'Отменено'
  }
  return texts[status] || status
}
</script>

<style scoped>
.dashboard-page h2 {
  margin: 0 0 5px 0;
  color: #303133;
}

.subtitle {
  margin: 0 0 25px 0;
  color: #909399;
  font-size: 14px;
}

.stat-row {
  margin-bottom: 25px;
}

.stat-card {
  display: flex;
  align-items: center;
  border-radius: 8px;
}

:deep(.stat-card .el-card__body) {
  display: flex;
  align-items: center;
  width: 100%;
  padding: 15px;
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 8px;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 24px;
  margin-right: 15px;
}

.events-color { background-color: #ecf5ff; color: #409eff; }
.artists-color { background-color: #f0f9eb; color: #67c23a; }
.tickets-color { background-color: #fdf6ec; color: #e6a23c; }
.money-color { background-color: #fef0f0; color: #f56c6c; }

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 3px;
}

.content-row {
  margin-top: 5px;
}

.content-card {
  border-radius: 8px;
  min-height: 300px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 15px;
  padding-top: 10px;
}

.action-btn {
  width: 100%;
  justify-content: flex-start;
  padding: 12px 15px;
  font-size: 14px;
  height: auto;
  margin: 0 !important;
}
</style>
