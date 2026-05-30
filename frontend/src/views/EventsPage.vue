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
      <el-table :data="events" v-loading="loading" style="width: 100%" border>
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
          :total="totalEvents"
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
            <el-form-item label="Площадка" prop="venue_id">
              <el-select v-model="form.venue_id" placeholder="Выберите площадку" style="width: 100%">
                <el-option 
                  v-for="v in venues" 
                  :key="v.venue_id" 
                  :label="v.name" 
                  :value="v.venue_id" 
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
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const userRole = computed(() => localStorage.getItem('user_role') || '')
const canEdit = computed(() => ['organizer', 'manager'].includes(userRole.value))

const loading = ref(false)
const submitLoading = ref(false)
const modalOpen = ref(false)
const editingId = ref(null)
const eventFormRef = ref(null)

const events = ref([])
const venues = ref([
  { venue_id: 1, name: 'Главный Зал КП' },
  { venue_id: 2, name: 'Малая сцена КП' }
])

const filters = reactive({
  status: '',
  dateRange: null
})

const form = reactive({
  title: '',
  event_date: '',
  event_type: '',
  budget: 0,
  venue_id: '',
  status: 'draft',
  description: ''
})

const rules = {
  title: [{ required: true, message: 'Введите название мероприятия', trigger: 'blur' }],
  event_date: [{ required: true, message: 'Выберите дату и время', trigger: 'change' }],
  event_type: [{ required: true, message: 'Выберите тип мероприятия', trigger: 'change' }],
  venue_id: [{ required: true, message: 'Выберите площадку', trigger: 'change' }]
}

// Пагинация
const currentPage = ref(1)
const pageSize = ref(20)
const totalEvents = ref(0)

const loadEvents = async () => {
  loading.value = true
  try {
    // В реальном приложении делаем запрос к API:
    // const params = {
    //   skip: (currentPage.value - 1) * pageSize.value,
    //   limit: pageSize.value,
    //   status: filters.status || undefined,
    //   date_from: filters.dateRange ? filters.dateRange[0] : undefined,
    //   date_to: filters.dateRange ? filters.dateRange[1] : undefined
    // }
    // const response = await axios.get('http://localhost:8000/api/events', { params })
    // events.value = response.data
    
    // Временный мок данных
    events.value = [
      { event_id: 1, title: 'Рок-Концерт группы Эхо', event_date: '2026-06-05T19:00:00', event_type: 'Концерт', venue_name: 'Главный Зал КП', venue_id: 1, budget: 150000.00, status: 'confirmed', description: 'Рок-хиты' },
      { event_id: 2, title: 'DJ Storm Club Set', event_date: '2026-06-12T22:00:00', event_type: 'Вечеринка', venue_name: 'Главный Зал КП', venue_id: 1, budget: 80000.00, status: 'planned', description: 'Электронная музыка' },
      { event_id: 3, title: 'Вечер инди-музыки (Акустика)', event_date: '2026-06-18T20:00:00', event_type: 'Концерт', venue_name: 'Малая сцена КП', venue_id: 2, budget: 35000.00, status: 'planned', description: 'Ламповый вечер' },
      { event_id: 4, title: 'Лекция "История винила"', event_date: '2026-06-25T18:00:00', event_type: 'Лекция', venue_name: 'Малая сцена КП', venue_id: 2, budget: 15000.00, status: 'draft', description: 'Вход свободный' }
    ]
    totalEvents.value = events.value.length
  } catch (error) {
    ElMessage.error('Не удалось загрузить мероприятия')
  } finally {
    loading.value = false
  }
}

const openCreateModal = () => {
  editingId.value = null
  Object.assign(form, {
    title: '',
    event_date: '',
    event_type: '',
    budget: 0,
    venue_id: '',
    status: 'draft',
    description: ''
  })
  modalOpen.value = true
}

const openEditModal = (row) => {
  editingId.value = row.event_id
  Object.assign(form, {
    title: row.title,
    event_date: row.event_date,
    event_type: row.event_type,
    budget: row.budget,
    venue_id: row.venue_id,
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
          // await axios.put(`http://localhost:8000/api/events/${editingId.value}`, form)
          ElMessage.success('Мероприятие успешно обновлено')
        } else {
          // await axios.post('http://localhost:8000/api/events', form)
          ElMessage.success('Мероприятие успешно создано')
        }
        modalOpen.value = false
        loadEvents()
      } catch (error) {
        ElMessage.error('Ошибка сохранения данных')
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
      // await axios.post(`http://localhost:8000/api/events/${row.event_id}/complete`)
      ElMessage.success('Мероприятие завершено и закрыто')
      loadEvents()
    } catch {
      ElMessage.error('Ошибка при закрытии мероприятия')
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
      // await axios.delete(`http://localhost:8000/api/events/${row.event_id}`)
      ElMessage.success('Мероприятие успешно удалено')
      loadEvents()
    } catch {
      ElMessage.error('Ошибка удаления')
    }
  })
}

const applyFilters = () => {
  currentPage.value = 1
  loadEvents()
}

const resetFilters = () => {
  filters.status = ''
  filters.dateRange = null
  currentPage.value = 1
  loadEvents()
}

const handlePageChange = (page) => {
  currentPage.value = page
  loadEvents()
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
