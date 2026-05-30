<template>
  <div class="equipment-page">
    <div class="page-header">
      <div>
        <h2>Учет концертного оборудования</h2>
        <p class="subtitle">Инвентаризация звукового, светового и сценического оборудования площадок</p>
      </div>
      <el-button type="primary" icon="Plus" @click="openCreateModal" v-if="canEdit">
        Добавить оборудование
      </el-button>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Площадка">
          <el-select v-model="filters.venue_id" placeholder="Все площадки" clearable style="width: 200px" @change="loadEquipment">
            <el-option 
              v-for="v in venues" 
              :key="v.venue_id" 
              :label="v.name" 
              :value="v.venue_id" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Тип">
          <el-select v-model="filters.type" placeholder="Все типы" clearable style="width: 150px" @change="loadEquipment">
            <el-option label="Звук" value="Звук" />
            <el-option label="Свет" value="Свет" />
            <el-option label="Сцена" value="Сцена" />
            <el-option label="Инструменты" value="Инструменты" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Статус">
          <el-select v-model="filters.status" placeholder="Все статусы" clearable style="width: 150px" @change="loadEquipment">
            <el-option label="Доступно" value="available" />
            <el-option label="Используется" value="in_use" />
            <el-option label="Ремонт/Обслуживание" value="maintenance" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица оборудования -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedEquipment" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="name" label="Наименование" min-width="180" />
        <el-table-column prop="type" label="Тип оборудования" width="140" />
        <el-table-column prop="status" label="Статус" width="150" align="center">
          <template #default="scope">
            <el-tag :type="getStatusTag(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="ownership" label="Владение" width="130" align="center">
          <template #default="scope">
            <el-tag :type="scope.row.ownership === 'own' ? 'success' : 'warning'">
              {{ scope.row.ownership === 'own' ? 'Собственное' : 'Аренда' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="cost" label="Стоимость / сутки" width="150" align="right">
          <template #default="scope">
            {{ formatMoney(scope.row.cost) }}
          </template>
        </el-table-column>
        <el-table-column prop="venue_name" label="Площадка" min-width="150" />
        <el-table-column prop="description" label="Описание / Серийный №" min-width="180" show-overflow-tooltip />
        
        <el-table-column label="Действия" width="180" fixed="right" align="center" v-if="canEdit">
          <template #default="scope">
            <el-button-group>
              <el-button 
                type="primary" 
                size="small" 
                icon="Edit" 
                @click="openEditModal(scope.row)"
              >
                Редакт.
              </el-button>
              
              <el-button 
                type="danger" 
                size="small" 
                icon="Delete" 
                @click="handleDelete(scope.row)"
              />
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- Пагинация -->
      <div class="pagination-container" style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="totalEquipment"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно создания / редактирования -->
    <el-dialog
      v-model="modalOpen"
      :title="editingId ? 'Редактирование оборудования' : 'Добавление оборудования'"
      width="500px"
      destroy-on-close
    >
      <el-form :model="form" :rules="rules" ref="equipmentFormRef" label-position="top">
        <el-form-item label="Наименование прибора" prop="name">
          <el-input v-model="form.name" placeholder="Например: Акустическая система JBL PRX815" />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Тип оборудования" prop="type">
              <el-select v-model="form.type" placeholder="Выберите тип" style="width: 100%">
                <el-option label="Звук" value="Звук" />
                <el-option label="Свет" value="Свет" />
                <el-option label="Сцена" value="Сцена" />
                <el-option label="Инструменты" value="Инструменты" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Размещение (площадка)" prop="venue_id">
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
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Текущий статус" prop="status">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="Доступно" value="available" />
                <el-option label="Используется" value="in_use" />
                <el-option label="В ремонте" value="maintenance" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Собственность" prop="ownership">
              <el-select v-model="form.ownership" style="width: 100%">
                <el-option label="Собственное площадки" value="own" />
                <el-option label="Арендованное (прокат)" value="rented" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="Стоимость использования / суток (₽)" prop="cost">
              <el-input-number v-model="form.cost" :min="0" style="width: 100%" :controls="false" placeholder="0.00" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="Описание / Характеристики" prop="description">
          <el-input v-model="form.description" type="textarea" rows="3" placeholder="Серийный номер, состояние прибора, особенности..." />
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
import client from '../api/client'

const userRole = computed(() => localStorage.getItem('user_role') || '')
const canEdit = computed(() => ['organizer', 'tech_director'].includes(userRole.value))

const loading = ref(false)
const submitLoading = ref(false)
const modalOpen = ref(false)
const editingId = ref(null)
const equipmentFormRef = ref(null)

const equipment = ref([])
const venues = ref([])

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)
const totalEquipment = ref(0)

const paginatedEquipment = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return equipment.value.slice(start, end)
})

const filters = reactive({
  venue_id: '',
  type: '',
  status: ''
})

const form = reactive({
  name: '',
  type: '',
  status: 'available',
  ownership: 'own',
  cost: 0,
  description: '',
  venue_id: ''
})

const rules = {
  name: [{ required: true, message: 'Введите наименование оборудования', trigger: 'blur' }],
  type: [{ required: true, message: 'Укажите тип', trigger: 'change' }],
  venue_id: [{ required: true, message: 'Укажите площадку размещения', trigger: 'change' }]
}

// Загрузка оборудования
const loadEquipment = async () => {
  currentPage.value = 1
  loading.value = true
  try {
    const params = {
      venue_id: filters.venue_id || undefined,
      type: filters.type || undefined,
      status: filters.status || undefined
    }
    const res = await client.get('/api/equipment/', { params })
    equipment.value = res.data
    totalEquipment.value = equipment.value.length
  } catch (error) {
    ElMessage.error('Не удалось загрузить данные по оборудованию')
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page) => {
  currentPage.value = page
}

const openCreateModal = () => {
  editingId.value = null
  Object.assign(form, {
    name: '',
    type: '',
    status: 'available',
    ownership: 'own',
    cost: 0,
    description: '',
    venue_id: 1
  })
  modalOpen.value = true
}

const openEditModal = (row) => {
  editingId.value = row.equipment_id
  Object.assign(form, {
    name: row.name,
    type: row.type,
    status: row.status,
    ownership: row.ownership,
    cost: row.cost || 0,
    description: row.description || '',
    venue_id: row.venue_id
  })
  modalOpen.value = true
}

const handleSubmit = async () => {
  if (!equipmentFormRef.value) return
  await equipmentFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        if (editingId.value) {
          await client.put(`/api/equipment/${editingId.value}`, form)
          ElMessage.success('Запись оборудования обновлена')
        } else {
          await client.post('/api/equipment/', form)
          ElMessage.success('Оборудование успешно добавлено')
        }
        modalOpen.value = false
        loadEquipment()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || 'Ошибка сохранения')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm(
    `Вы действительно хотите удалить прибор "${row.name}" из базы?`,
    'Внимание',
    {
      confirmButtonText: 'Да, удалить',
      cancelButtonText: 'Отмена',
      type: 'danger'
    }
  ).then(async () => {
    try {
      await client.delete(`/api/equipment/${row.equipment_id}`)
      ElMessage.success('Запись успешно удалена')
      loadEquipment()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка удаления')
    }
  })
}

// Форматирование
const getStatusTag = (status) => {
  const tags = {
    available: 'success',
    in_use: 'primary',
    maintenance: 'danger'
  }
  return tags[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    available: 'Доступно',
    in_use: 'В работе',
    maintenance: 'Ремонт/ТО'
  }
  return texts[status] || status
}

const formatMoney = (value) => {
  if (value === null || value === undefined) return '0.00 ₽'
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB' }).format(value)
}

const loadVenues = async () => {
  try {
    const res = await client.get('/api/events/venues')
    venues.value = res.data
  } catch (error) {
    console.error('Ошибка загрузки площадок:', error)
  }
}

onMounted(() => {
  loadEquipment()
  loadVenues()
})
</script>

<style scoped>
.equipment-page {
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
