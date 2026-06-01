<template>
  <div class="bookings-page">
    <div class="page-header">
      <div>
        <h2>Бронирования артистов</h2>
        <p class="subtitle">Согласование условий выступлений, гонораров, дат и технических райдеров</p>
      </div>
      <el-button type="primary" icon="Plus" @click="openCreateModal" v-if="canEdit">
        Создать бронирование
      </el-button>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never" style="margin-bottom: 20px; border-radius: 8px;">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Поиск">
          <el-input v-model="filters.search" placeholder="Поиск по артисту, событию, условиям..." clearable style="width: 320px;" />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица бронирований -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedBookings" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="artist_name" label="Артист" min-width="180" />
        <el-table-column prop="event_title" label="Мероприятие" min-width="200" />
        <el-table-column prop="fee" label="Гонорар" width="150">
          <template #default="scope">
            {{ formatMoney(scope.row.fee) }}
          </template>
        </el-table-column>
        <el-table-column prop="booking_date" label="Дата брони" width="130">
          <template #default="scope">
            {{ formatDate(scope.row.booking_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="Статус" width="150" align="center">
          <template #default="scope">
            <el-tag :type="getStatusTag(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="notes" label="Заметки" min-width="200" show-overflow-tooltip />
        
        <el-table-column label="Действия" width="280" fixed="right" align="center">
          <template #default="scope">
            <el-button-group>
              <el-button 
                type="info" 
                size="small" 
                icon="Document" 
                @click="openRiderEditor(scope.row)"
              >
                Райдер
              </el-button>
              
              <el-button 
                type="success" 
                size="small" 
                icon="Check" 
                @click="handleConfirm(scope.row)"
                :disabled="scope.row.status !== 'negotiation'"
                v-if="canEdit"
              >
                Подтвердить
              </el-button>
              
              <el-button 
                type="warning" 
                size="small" 
                icon="Close" 
                @click="handleCancel(scope.row)"
                :disabled="scope.row.status !== 'negotiation'"
                v-if="canEdit"
              >
                Отменить
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- Пагинация -->
      <div class="pagination-container" style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="filteredBookings.length"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно создания / редактирования -->
    <el-dialog
      v-model="modalOpen"
      title="Создание бронирования"
      width="500px"
      destroy-on-close
    >
      <el-form :model="form" :rules="rules" ref="bookingFormRef" label-position="top">
        <el-form-item label="Выберите артиста" prop="id_artist">
          <el-select v-model="form.id_artist" placeholder="Выберите артиста" style="width: 100%" filterable>
            <el-option 
              v-for="a in artists" 
              :key="a.id_artist" 
              :label="a.name" 
              :value="a.id_artist" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Выберите мероприятие" prop="id_event">
          <el-select v-model="form.id_event" placeholder="Выберите мероприятие" style="width: 100%" filterable>
            <el-option 
              v-for="e in events" 
              :key="e.id_event" 
              :label="`${e.title} (${formatEventDate(e.event_date)})`" 
              :value="e.id_event" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Размер гонорара (₽)" prop="fee">
          <el-input-number v-model="form.fee" :min="0" style="width: 100%" :controls="false" />
        </el-form-item>
        
        <el-form-item label="Примечания / Условия" prop="notes">
          <el-input v-model="form.notes" type="textarea" rows="3" placeholder="Особые требования или примечания" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="modalOpen = false">Отмена</el-button>
          <el-button type="primary" :loading="submitLoading" @click="handleSubmit">
            Создать
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- Drawer для редактирования технического райдера -->
    <el-drawer
      v-model="riderDrawerOpen"
      :title="`Редактирование райдера: ${selectedBooking?.artist_name}`"
      size="500px"
      destroy-on-close
    >
      <div v-loading="riderLoading" style="height: 100%; display: flex; flex-direction: column;">
        <el-form :model="riderForm" label-position="top" style="flex: 1;">
          <el-form-item label="Текстовые требования (звук, свет, сцена)" prop="requirements">
            <el-input 
              v-model="riderForm.requirements" 
              type="textarea" 
              rows="12" 
              placeholder="Введите требования к сцене и аппаратуре..."
            />
          </el-form-item>
        </el-form>
        
        <div class="drawer-footer" style="margin-top: 20px; display: flex; justify-content: flex-end; gap: 10px;">
          <el-button @click="riderDrawerOpen = false">Закрыть</el-button>
          <el-button type="primary" :loading="riderSubmitLoading" @click="handleSaveRider">
            Сохранить райдер
          </el-button>
        </div>
      </div>
    </el-drawer>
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
const bookingFormRef = ref(null)

const bookings = ref([])
const artists = ref([])
const events = ref([])

const filters = reactive({
  search: ''
})

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)

watch(() => filters.search, () => {
  currentPage.value = 1
})

const filteredBookings = computed(() => {
  return bookings.value.filter(b => {
    if (!filters.search) return true
    const q = filters.search.toLowerCase()
    const cleanQ = q.replace(/\D/g, '')
    const artistMatch = b.artist_name ? b.artist_name.toLowerCase().includes(q) : false
    const artistPhoneMatch = b.artist_phone ? (
      b.artist_phone.toLowerCase().includes(q) || 
      (cleanQ && b.artist_phone.replace(/\D/g, '').includes(cleanQ))
    ) : false
    const eventMatch = b.event_title ? b.event_title.toLowerCase().includes(q) : false
    const notesMatch = b.notes ? b.notes.toLowerCase().includes(q) : false
    return artistMatch || artistPhoneMatch || eventMatch || notesMatch
  })
})

const paginatedBookings = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredBookings.value.slice(start, end)
})

const form = reactive({
  id_artist: '',
  id_event: '',
  fee: 0,
  notes: ''
})

const rules = {
  id_artist: [{ required: true, message: 'Выберите артиста', trigger: 'change' }],
  id_event: [{ required: true, message: 'Выберите мероприятие', trigger: 'change' }]
}

// Загрузка бронирований
const loadBookings = async () => {
  currentPage.value = 1
  loading.value = true
  try {
    const response = await client.get('/api/bookings/')
    bookings.value = response.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить бронирования')
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page) => {
  currentPage.value = page
}

// Загрузка справочников для создания
const loadRelations = async () => {
  try {
    const artistsRes = await client.get('/api/artists/')
    artists.value = artistsRes.data
    
    const eventsRes = await client.get('/api/events/')
    // Выбираем только запланированные или черновики для новых броней
    events.value = eventsRes.data.filter(e => ['draft', 'planned'].includes(e.status))
  } catch (error) {
    ElMessage.error('Не удалось загрузить списки артистов и площадок')
  }
}

const openCreateModal = () => {
  Object.assign(form, {
    id_artist: '',
    id_event: '',
    fee: 0,
    notes: ''
  })
  modalOpen.value = true
  loadRelations()
}

const handleSubmit = async () => {
  if (!bookingFormRef.value) return
  await bookingFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        await client.post('/api/bookings/', form)
        ElMessage.success('Бронирование успешно создано')
        modalOpen.value = false
        loadBookings()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || 'Ошибка создания бронирования')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

const handleConfirm = (row) => {
  ElMessageBox.confirm(
    `Подтвердить бронирование артиста "${row.artist_name}" на мероприятие "${row.event_title}"? Это переведет соответствующее мероприятие в статус "Подтверждено".`,
    'Подтверждение брони',
    {
      confirmButtonText: 'Подтвердить',
      cancelButtonText: 'Отмена',
      type: 'success'
    }
  ).then(async () => {
    try {
      await client.post(`/api/bookings/${row.id_booking}/confirm`)
      ElMessage.success('Бронирование и мероприятие успешно подтверждены')
      loadBookings()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка подтверждения')
    }
  })
}

const handleCancel = (row) => {
  ElMessageBox.confirm(
    `Отменить бронирование артиста "${row.artist_name}"?`,
    'Отмена бронирования',
    {
      confirmButtonText: 'Да, отменить',
      cancelButtonText: 'Назад',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await client.post(`/api/bookings/${row.id_booking}/cancel`)
      ElMessage.success('Бронирование успешно отменено')
      loadBookings()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка отмены')
    }
  })
}

// Технический райдер (редактирование)
const riderDrawerOpen = ref(false)
const riderLoading = ref(false)
const riderSubmitLoading = ref(false)
const selectedBooking = ref(null)
const riderForm = reactive({
  requirements: ''
})

const openRiderEditor = async (booking) => {
  selectedBooking.value = booking
  riderDrawerOpen.value = true
  riderLoading.value = true
  riderForm.requirements = ''
  try {
    const res = await client.get(`/api/bookings/${booking.id_booking}/rider`)
    riderForm.requirements = res.data.requirements
  } catch (error) {
    // Если райдера нет, оставляем пустым
    riderForm.requirements = ''
  } finally {
    riderLoading.value = false
  }
}

const handleSaveRider = async () => {
  riderSubmitLoading.value = true
  try {
    await client.post(`/api/bookings/${selectedBooking.value.id_booking}/rider`, {
      requirements: riderForm.requirements,
      id_booking: selectedBooking.value.id_booking
    })
    ElMessage.success('Технический райдер сохранен')
    riderDrawerOpen.value = false
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || 'Не удалось сохранить технический райдер')
  } finally {
    riderSubmitLoading.value = false
  }
}

// Форматирование
const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU')
}

const formatEventDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: '2-digit' })
}

const formatMoney = (value) => {
  if (value === null || value === undefined) return '0.00 ₽'
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB' }).format(value)
}

const getStatusTag = (status) => {
  const tags = {
    negotiation: 'info',
    confirmed: 'success',
    cancelled: 'danger'
  }
  return tags[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    negotiation: 'Согласование',
    confirmed: 'Подтверждено',
    cancelled: 'Отменено'
  }
  return texts[status] || status
}

onMounted(() => {
  loadBookings()
})
</script>

<style scoped>
.bookings-page {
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
.table-card {
  border-radius: 8px;
}
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
