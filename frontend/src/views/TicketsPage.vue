<template>
  <div class="tickets-page">
    <div class="page-header">
      <div>
        <h2>Продажа и возврат билетов</h2>
        <p class="subtitle">Учет проданных мест, оформление продаж, возвратов и печать списков гостей</p>
      </div>
      <el-button type="primary" icon="Plus" @click="openGenerateModal" v-if="canEdit">
        Выпустить билеты
      </el-button>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Поиск">
          <el-input v-model="filters.search" placeholder="Поиск по событию, категории, покупателю..." clearable style="width: 320px;" />
        </el-form-item>

        <el-form-item label="Мероприятие">
          <el-select v-model="filters.id_event" placeholder="Все мероприятия" filterable clearable style="width: 250px">
            <el-option 
              v-for="e in events" 
              :key="e.id_event" 
              :label="e.title" 
              :value="e.id_event" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Статус">
          <el-select v-model="filters.status" placeholder="Все статусы" clearable style="width: 150px">
            <el-option label="Свободен" value="free" />
            <el-option label="Продан" value="sold" />
            <el-option label="Возврат" value="refunded" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица билетов -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedTickets" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="event_title" label="Мероприятие" min-width="200" />
        <el-table-column prop="category" label="Категория места" width="160" />
        <el-table-column prop="price" label="Цена" width="120">
          <template #default="scope">
            {{ formatMoney(scope.row.price) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="Статус" width="120" align="center">
          <template #default="scope">
            <el-tag :type="getStatusTag(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="buyer_name" label="Покупатель" min-width="150" />
        <el-table-column prop="buyer_phone" label="Телефон" width="140" />
        <el-table-column prop="sold_at" label="Время продажи" width="150">
          <template #default="scope">
            {{ formatDateTime(scope.row.sold_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="Действия" width="200" fixed="right" align="center">
          <template #default="scope">
            <el-button-group>
              <el-button 
                type="success" 
                size="small" 
                icon="ShoppingCart" 
                @click="openSellModal(scope.row)"
                :disabled="scope.row.status !== 'free'"
              >
                Продать
              </el-button>
              
              <el-button 
                type="danger" 
                size="small" 
                icon="RefreshLeft" 
                @click="handleRefund(scope.row)"
                :disabled="scope.row.status !== 'sold'"
              >
                Возврат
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
          :total="filteredTickets.length"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно выпуска/генерации билетов -->
    <el-dialog
      v-model="generateModalOpen"
      title="Выпуск тиража билетов"
      width="500px"
      destroy-on-close
    >
      <el-form :model="generateForm" :rules="generateRules" ref="generateFormRef" label-position="top">
        <el-form-item label="Мероприятие" prop="id_event">
          <el-select v-model="generateForm.id_event" placeholder="Выберите мероприятие" style="width: 100%">
            <el-option 
              v-for="e in events" 
              :key="e.id_event" 
              :label="e.title" 
              :value="e.id_event" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Категория (например: Танцпол, Фан-зона, VIP)" prop="category">
          <el-input v-model="generateForm.category" placeholder="Введите категорию билета" />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Цена билета (₽)" prop="price">
              <el-input-number v-model="generateForm.price" :min="0" style="width: 100%" :controls="false" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Количество билетов" prop="quantity">
              <el-input-number v-model="generateForm.quantity" :min="1" :max="300" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="generateModalOpen = false">Отмена</el-button>
          <el-button type="primary" :loading="generateLoading" @click="handleGenerate">
            Выпустить
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- Модальное окно продажи билета -->
    <el-dialog
      v-model="sellModalOpen"
      title="Оформление продажи билета"
      width="450px"
      destroy-on-close
    >
      <el-form :model="sellForm" :rules="sellRules" ref="sellFormRef" label-position="top">
        <el-form-item label="ФИО Покупателя" prop="buyer_name">
          <el-input v-model="sellForm.buyer_name" placeholder="Иванов Иван Иванович" />
        </el-form-item>
        
        <el-form-item label="Контактный телефон" prop="buyer_phone">
          <el-input v-model="sellForm.buyer_phone" placeholder="+7-999-999-99-99" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="sellModalOpen = false">Отмена</el-button>
          <el-button type="success" :loading="sellLoading" @click="handleSellSubmit">
            Оформить продажу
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
const canEdit = computed(() => ['organizer', 'cashier'].includes(userRole.value))

const loading = ref(false)
const generateModalOpen = ref(false)
const generateLoading = ref(false)
const generateFormRef = ref(null)

const sellModalOpen = ref(false)
const sellLoading = ref(false)
const sellFormRef = ref(null)

const tickets = ref([])
const events = ref([])

const filters = reactive({
  search: '',
  status: '',
  id_event: ''
})

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)

watch(() => [filters.search, filters.status, filters.id_event], () => {
  currentPage.value = 1
})

const filteredTickets = computed(() => {
  return tickets.value.filter(t => {
    if (filters.status && t.status !== filters.status) return false
    if (filters.id_event && t.id_event !== filters.id_event) return false
    if (filters.search) {
      const q = filters.search.toLowerCase()
      const cleanQ = q.replace(/\D/g, '')
      const eventMatch = t.event_title ? t.event_title.toLowerCase().includes(q) : false
      const categoryMatch = t.category ? t.category.toLowerCase().includes(q) : false
      const buyerMatch = t.buyer_name ? t.buyer_name.toLowerCase().includes(q) : false
      const phoneMatch = t.buyer_phone ? (
        t.buyer_phone.toLowerCase().includes(q) || 
        (cleanQ && t.buyer_phone.replace(/\D/g, '').includes(cleanQ))
      ) : false
      if (!eventMatch && !categoryMatch && !buyerMatch && !phoneMatch) return false
    }
    return true
  })
})

const paginatedTickets = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredTickets.value.slice(start, end)
})


const generateForm = reactive({
  id_event: '',
  category: '',
  price: 0,
  quantity: 10
})

const generateRules = {
  id_event: [{ required: true, message: 'Выберите мероприятие', trigger: 'change' }],
  category: [{ required: true, message: 'Введите категорию', trigger: 'blur' }],
  price: [{ required: true, message: 'Укажите цену', trigger: 'blur' }]
}

const selectedTicket = ref(null)
const sellForm = reactive({
  buyer_name: '',
  buyer_phone: ''
})

const sellRules = {
  buyer_name: [{ required: true, message: 'Введите имя покупателя', trigger: 'blur' }],
  buyer_phone: [{ required: true, message: 'Введите телефон', trigger: 'blur' }]
}

// Загрузка справочника событий
const loadEvents = async () => {
  try {
    const res = await client.get('/api/events/?limit=10000')
    events.value = res.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить мероприятия')
  }
}

// Загрузка билетов
const loadTickets = async () => {
  currentPage.value = 1
  loading.value = true
  try {
    const params = {
      limit: 10000
    }
    const res = await client.get('/api/tickets/', { params })
    tickets.value = res.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить билеты')
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page) => {
  currentPage.value = page
}

// Открытие модалки выпуска
const openGenerateModal = () => {
  Object.assign(generateForm, {
    id_event: events.value.length > 0 ? events.value[0].id_event : '',
    category: '',
    price: 0,
    quantity: 20
  })
  generateModalOpen.value = true
}

// Выпуск билетов в цикле
const handleGenerate = async () => {
  if (!generateFormRef.value) return
  await generateFormRef.value.validate(async (valid) => {
    if (valid) {
      generateLoading.value = true
      try {
        const promises = []
        for (let i = 0; i < generateForm.quantity; i++) {
          promises.push(
            client.post('/api/tickets/', {
              id_event: generateForm.id_event,
              category: generateForm.category,
              price: generateForm.price
            })
          )
        }
        await Promise.all(promises)
        ElMessage.success(`Успешно выпущено ${generateForm.quantity} билетов`)
        generateModalOpen.value = false
        loadTickets()
      } catch (error) {
        ElMessage.error('Ошибка выпуска билетов')
      } finally {
        generateLoading.value = false
      }
    }
  })
}

// Оформление продажи
const openSellModal = (ticket) => {
  selectedTicket.value = ticket
  Object.assign(sellForm, {
    buyer_name: '',
    buyer_phone: ''
  })
  sellModalOpen.value = true
}

const handleSellSubmit = async () => {
  if (!sellFormRef.value) return
  await sellFormRef.value.validate(async (valid) => {
    if (valid) {
      sellLoading.value = true
      try {
        await client.post(`/api/tickets/${selectedTicket.value.id_ticket}/sell`, sellForm)
        ElMessage.success('Билет успешно продан!')
        sellModalOpen.value = false
        loadTickets()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || 'Не удалось оформить продажу билета')
      } finally {
        sellLoading.value = false
      }
    }
  })
}

// Оформление возврата
const handleRefund = (ticket) => {
  ElMessageBox.confirm(
    `Оформить возврат билета #${ticket.id_ticket} (${ticket.category}) на сумму ${formatMoney(ticket.price)}?`,
    'Возврат билета',
    {
      confirmButtonText: 'Оформить возврат',
      cancelButtonText: 'Отмена',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await client.post(`/api/tickets/${ticket.id_ticket}/refund`)
      ElMessage.success('Возврат успешно оформлен')
      loadTickets()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка при возврате билета')
    }
  })
}

// Форматирование
const formatMoney = (value) => {
  if (value === null || value === undefined) return '0.00 ₽'
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB' }).format(value)
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const getStatusTag = (status) => {
  const tags = {
    free: 'success',
    sold: 'primary',
    refunded: 'info'
  }
  return tags[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    free: 'Свободен',
    sold: 'Продан',
    refunded: 'Возвращен'
  }
  return texts[status] || status
}

onMounted(() => {
  loadEvents()
  loadTickets()
})
</script>

<style scoped>
.tickets-page {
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
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
