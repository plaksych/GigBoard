<template>
  <div class="events-page">
    <div class="page-header">
      <div>
        <h2>Управление мероприятиями</h2>
        <p class="subtitle">Планирование, подтверждение и закрытие концертов</p>
      </div>
      <el-button type="primary" icon="Plus" @click="openCreateModal" v-if="canEdit">
        Создать мероприятие
      </el-button>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Поиск">
          <el-input v-model="filters.search" placeholder="Поиск по названию..." clearable style="width: 200px" @keyup.enter="applyFilters" />
        </el-form-item>

        <el-form-item label="Площадка">
          <el-select v-model="filters.id_venue" placeholder="Все площадки" clearable style="width: 180px">
            <el-option 
              v-for="v in venues" 
              :key="v.id_venue" 
              :label="v.name" 
              :value="v.id_venue" 
            />
          </el-select>
        </el-form-item>

        <el-form-item label="Статус">
          <el-select v-model="filters.status" placeholder="Все статусы" clearable style="width: 180px">
            <el-option label="Черновик" value="draft" />
            <el-option label="Запланировано" value="planned" />
            <el-option label="Подтверждено" value="confirmed" />
            <el-option label="Завершено" value="completed" />
            <el-option label="Отменено" value="cancelled" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Период проведения">
          <el-date-picker
            v-model="filters.dateRange"
            type="daterange"
            range-separator="до"
            start-placeholder="С"
            end-placeholder="По"
            format="DD.MM.YYYY"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="applyFilters">Применить</el-button>
          <el-button @click="resetFilters">Сбросить</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица мероприятий -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedEvents" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="title" label="Название" min-width="180" />
        <el-table-column prop="event_date" label="Дата и время" width="160">
          <template #default="scope">
            {{ formatDate(scope.row.event_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="event_type" label="Тип" width="130" />
        <el-table-column prop="venue_name" label="Площадка" min-width="150" />
        <el-table-column prop="budget" label="Бюджет" width="130">
          <template #default="scope">
            {{ formatMoney(scope.row.budget) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="Статус" width="130" align="center">
          <template #default="scope">
            <el-tag :type="getStatusTag(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="Действия" width="220" fixed="right" align="center" v-if="canEdit">
          <template #default="scope">
            <el-button-group>
              <el-button 
                type="primary" 
                size="small" 
                icon="Edit" 
                @click="openEditModal(scope.row)"
                :disabled="scope.row.status === 'completed' || scope.row.status === 'cancelled'"
              >
                Редакт.
              </el-button>
              
              <el-button 
                type="success" 
                size="small" 
                icon="Check" 
                @click="handleCompleteEvent(scope.row)"
                :disabled="scope.row.status !== 'confirmed'"
              >
                Закрыть
              </el-button>

              <el-button 
                type="danger" 
                size="small" 
                icon="Delete" 
                @click="handleDeleteEvent(scope.row)"
                :disabled="scope.row.status === 'completed'"
              />
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- Пагинация -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="filteredEvents.length"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно создания / редактирования -->
    <el-dialog
      v-model="modalOpen"
      :title="editingId ? 'Редактирование мероприятия' : 'Создание мероприятия'"
      width="500px"
      destroy-on-close
    >
      <el-form :model="form" :rules="rules" ref="eventFormRef" label-position="top">
        <el-form-item label="Название мероприятия" prop="title">
          <el-input v-model="form.title" placeholder="Введите название" />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Дата и время" prop="event_date">
              <el-date-picker
                v-model="form.event_date"
                type="datetime"
                placeholder="Выберите дату"
                format="DD.MM.YYYY HH:mm"
                value-format="YYYY-MM-DDTHH:mm:ss"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Тип мероприятия" prop="event_type">
              <el-select v-model="form.event_type" placeholder="Выберите тип" style="width: 100%">
                <el-option label="Концерт" value="Концерт" />
                <el-option label="Фестиваль" value="Фестиваль" />
                <el-option label="Вечеринка" value="Вечеринка" />
                <el-option label="Лекция" value="Лекция" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Площадка" prop="id_venue">
              <el-select v-model="form.id_venue" placeholder="Выберите площадку" style="width: 100%">
                <el-option 
                  v-for="v in venues" 
                  :key="v.id_venue" 
                  :label="v.name" 
                  :value="v.id_venue" 
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Бюджет (₽)" prop="budget">
              <el-input-number v-model="form.budget" :min="0" style="width: 100%" :controls="false" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="Статус" prop="status" v-if="editingId">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="Черновик" value="draft" />
            <el-option label="Запланировано" value="planned" />
            <el-option label="Подтверждено" value="confirmed" />
            <el-option label="Отменено" value="cancelled" />
          </el-select>
        </el-form-item>

        <el-form-item label="Описание" prop="description">
          <el-input v-model="form.description" type="textarea" rows="3" placeholder="Дополнительная информация" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="modalOpen = false">Отмена</el-button>
          <el-button type="primary" :loading="submitLoading" @click="handleSubmit">
            Сохранить
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import client from '../api/client'

const userRole = computed(() => localStorage.getItem('user_role') || '')
const canEdit = computed(() => ['organizer', 'manager'].includes(userRole.value))

const loading = ref(false)
const submitLoading = ref(false)
const modalOpen = ref(false)
const editingId = ref(null)
const eventFormRef = ref(null)

const events = ref([])
const venues = ref([])

const filters = reactive({
  status: '',
  dateRange: null,
  id_venue: '',
  search: ''
})

const form = reactive({
  title: '',
  event_date: '',
  event_type: '',
  budget: 0,
  id_venue: '',
  status: 'draft',
  description: ''
})

const rules = {
  title: [{ required: true, message: 'Введите название мероприятия', trigger: 'blur' }],
  event_date: [{ required: true, message: 'Выберите дату и время', trigger: 'change' }],
  event_type: [{ required: true, message: 'Выберите тип мероприятия', trigger: 'change' }],
  id_venue: [{ required: true, message: 'Выберите площадку', trigger: 'change' }]
}

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)

watch(() => [filters.status, filters.dateRange, filters.id_venue, filters.search], () => {
  currentPage.value = 1
})

const filteredEvents = computed(() => {
  return events.value.filter(e => {
    if (filters.status && e.status !== filters.status) return false
    if (filters.id_venue && e.id_venue !== filters.id_venue) return false
    if (filters.search && !e.title.toLowerCase().includes(filters.search.toLowerCase())) return false
    if (filters.dateRange) {
      const evDate = new Date(e.event_date)
      const startDate = new Date(filters.dateRange[0] + 'T00:00:00')
      const endDate = new Date(filters.dateRange[1] + 'T23:59:59')
      if (evDate < startDate || evDate > endDate) return false
    }
    return true
  })
})

const paginatedEvents = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredEvents.value.slice(start, end)
})

const loadEvents = async () => {
  loading.value = true
  try {
    const response = await client.get('/api/events/', { params: { limit: 10000 } })
    events.value = response.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить мероприятия')
  } finally {
    loading.value = false
  }
}

const loadVenues = async () => {
  try {
    const res = await client.get('/api/events/venues')
    venues.value = res.data
  } catch (error) {
    console.error('Ошибка загрузки площадок:', error)
  }
}

const openCreateModal = () => {
  editingId.value = null
  Object.assign(form, {
    title: '',
    event_date: '',
    event_type: '',
    budget: 0,
    id_venue: '',
    status: 'draft',
    description: ''
  })
  modalOpen.value = true
}

const openEditModal = (row) => {
  editingId.value = row.id_event
  Object.assign(form, {
    title: row.title,
    event_date: row.event_date,
    event_type: row.event_type,
    budget: row.budget,
    id_venue: row.id_venue,
    status: row.status,
    description: row.description || ''
  })
  modalOpen.value = true
}

const handleSubmit = async () => {
  if (!eventFormRef.value) return
  await eventFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        if (editingId.value) {
          await client.put(`/api/events/${editingId.value}`, form)
          ElMessage.success('Мероприятие успешно обновлено')
        } else {
          await client.post('/api/events/', form)
          ElMessage.success('Мероприятие успешно создано')
        }
        modalOpen.value = false
        loadEvents()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || 'Ошибка сохранения данных')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

const handleCompleteEvent = (row) => {
  ElMessageBox.confirm(
    `Вы действительно хотите закрыть мероприятие "${row.title}"? Это переведет его в статус "Завершено".`,
    'Подтверждение закрытия',
    {
      confirmButtonText: 'Да, закрыть',
      cancelButtonText: 'Отмена',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await client.post(`/api/events/${row.id_event}/complete`)
      ElMessage.success('Мероприятие завершено и закрыто')
      loadEvents()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка при закрытии мероприятия')
    }
  })
}

const handleDeleteEvent = (row) => {
  ElMessageBox.confirm(
    `Вы действительно хотите удалить мероприятие "${row.title}"?`,
    'Внимание',
    {
      confirmButtonText: 'Да, удалить',
      cancelButtonText: 'Отмена',
      type: 'danger'
    }
  ).then(async () => {
    try {
      await client.delete(`/api/events/${row.id_event}`)
      ElMessage.success('Мероприятие успешно удалено')
      loadEvents()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка удаления')
    }
  })
}

const applyFilters = () => {
  currentPage.value = 1
}

const resetFilters = () => {
  filters.status = ''
  filters.dateRange = null
  filters.id_venue = ''
  filters.search = ''
  currentPage.value = 1
}

const handlePageChange = (page) => {
  currentPage.value = page
}

// Форматирование данных
const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const formatMoney = (value) => {
  if (value === null || value === undefined) return '0.00 ₽'
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB' }).format(value)
}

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

onMounted(() => {
  loadEvents()
  loadVenues()
})
</script>

<style scoped>
.events-page {
  padding: 10px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 5px 0;
  color: #303133;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.filter-card {
  margin-bottom: 20px;
  border-radius: 8px;
}

.table-card {
  border-radius: 8px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
