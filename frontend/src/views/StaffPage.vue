<template>
  <div class="staff-page">
    <div class="page-header">
      <div>
        <h2>Технический персонал</h2>
        <p class="subtitle">Справочник сотрудников концертной площадки и распределение смен на мероприятия</p>
      </div>
      <el-button-group v-if="canEdit">
        <el-button type="success" icon="Calendar" @click="openAssignmentDrawer">
          Назначения на события
        </el-button>
        <el-button type="primary" icon="Plus" @click="openCreateModal">
          Добавить сотрудника
        </el-button>
      </el-button-group>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never" style="margin-bottom: 20px; border-radius: 8px;">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Поиск">
          <el-input v-model="filters.search" placeholder="Поиск по ФИО, контактам..." clearable style="width: 250px" />
        </el-form-item>
        
        <el-form-item label="Квалификация">
          <el-select v-model="filters.role" placeholder="Все роли" clearable style="width: 180px">
            <el-option label="Звукорежиссер" value="Звукорежиссер" />
            <el-option label="Светооператор" value="Светооператор" />
            <el-option label="Стейдж-менеджер" value="Стейдж-менеджер" />
            <el-option label="Монтажник" value="Монтажник" />
            <el-option label="Охранник" value="Охранник" />
            <el-option label="Администратор" value="Администратор" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица сотрудников -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedStaff" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="full_name" label="ФИО сотрудника" min-width="200" />
        <el-table-column prop="role" label="Основная квалификация" width="160" />
        <el-table-column prop="rate" label="Базовая ставка / смена" width="150" align="right">
          <template #default="scope">
            {{ formatMoney(scope.row.rate) }}
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="Контактный телефон" width="150" />
        <el-table-column prop="email" label="Email" min-width="180" />
        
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
          :total="filteredStaff.length"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно создания / редактирования сотрудника -->
    <el-dialog
      v-model="modalOpen"
      :title="editingId ? 'Редактирование профиля сотрудника' : 'Регистрация сотрудника в штат'"
      width="500px"
      destroy-on-close
    >
      <el-form :model="form" :rules="rules" ref="staffFormRef" label-position="top">
        <el-form-item label="ФИО сотрудника" prop="full_name">
          <el-input v-model="form.full_name" placeholder="Петров Петр Петрович" />
        </el-form-item>
        
        <el-form-item label="Квалификация / Специализация" prop="role">
          <el-select v-model="form.role" placeholder="Выберите специальность" style="width: 100%">
            <el-option label="Звукорежиссер" value="Звукорежиссер" />
            <el-option label="Светооператор" value="Светооператор" />
            <el-option label="Стейдж-менеджер" value="Стейдж-менеджер" />
            <el-option label="Монтажник" value="Монтажник" />
            <el-option label="Охранник" value="Охранник" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="Телефон для связи" prop="phone">
          <el-input v-model="form.phone" placeholder="+7-999-000-00-00" />
        </el-form-item>
        
        <el-form-item label="Email" prop="email">
          <el-input v-model="form.email" placeholder="example@mail.com" />
        </el-form-item>

        <el-form-item label="Базовая ставка за смену (₽)" prop="rate">
          <el-input-number v-model="form.rate" :min="0" style="width: 100%" :controls="false" placeholder="0.00" />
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

    <!-- Drawer для распределения на смены (назначения на события) -->
    <el-drawer
      v-model="assignmentDrawerOpen"
      title="Назначение сотрудников на мероприятия"
      size="650px"
      destroy-on-close
    >
      <div class="assignment-drawer-content" style="display: flex; flex-direction: column; height: 100%;">
        <!-- Выбор события -->
        <div style="margin-bottom: 20px;">
          <label style="font-weight: bold; display: block; margin-bottom: 8px;">Выберите мероприятие:</label>
          <el-select v-model="selectedEventId" placeholder="Выберите мероприятие" style="width: 100%" filterable @change="loadAssignments">
            <el-option 
              v-for="e in events" 
              :key="e.event_id" 
              :label="e.title" 
              :value="e.event_id" 
            />
          </el-select>
        </div>

        <div v-if="selectedEventId" style="flex: 1; display: flex; flex-direction: column; overflow: hidden;">
          <!-- Добавить назначение -->
          <el-card shadow="never" style="margin-bottom: 15px; background-color: #fcfcfc;">
            <h4 style="margin: 0 0 10px 0; color: #1e3c72;">Назначить сотрудника:</h4>
            <el-form :model="assignForm" :inline="true" size="small">
              <el-form-item label="Сотрудник">
                <el-select v-model="assignForm.staff_id" placeholder="ФИО" style="width: 170px" filterable>
                  <el-option 
                    v-for="s in staffList" 
                    :key="s.staff_id" 
                    :label="s.full_name" 
                    :value="s.staff_id" 
                  />
                </el-select>
              </el-form-item>
              
              <el-form-item label="Роль">
                <el-input v-model="assignForm.role_at_event" placeholder="Роль на площадке" style="width: 140px" />
              </el-form-item>
              
              <el-form-item label="Ставка (₽)">
                <el-input-number v-model="assignForm.rate" :min="0" :controls="false" style="width: 90px" />
              </el-form-item>
              
              <el-form-item>
                <el-button type="success" icon="Check" @click="handleAssign">Добавить</el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- Список текущих сотрудников на мероприятии -->
          <h4 style="margin: 5px 0 10px 0; color: #303133;">Назначенный персонал:</h4>
          <el-table :data="assignments" size="small" border style="flex: 1;" v-loading="assignmentsLoading">
            <el-table-column prop="staff_name" label="Сотрудник" min-width="150" />
            <el-table-column prop="role_at_event" label="Роль на событии" width="130" />
            <el-table-column prop="rate" label="Ставка" width="100">
              <template #default="scope">
                {{ formatMoney(scope.row.rate) }}
              </template>
            </el-table-column>
            <el-table-column label="Действия" width="90" align="center">
              <template #default="scope">
                <el-button 
                  type="danger" 
                  size="small" 
                  icon="Delete" 
                  circle
                  @click="handleRemoveAssignment(scope.row)"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
        <el-empty v-else description="Выберите мероприятие в выпадающем списке выше для работы со сменами" />
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import client from '../api/client'

const userRole = computed(() => localStorage.getItem('user_role') || '')
const canEdit = computed(() => ['organizer', 'tech_director'].includes(userRole.value))

const loading = ref(false)
const submitLoading = ref(false)
const modalOpen = ref(false)
const editingId = ref(null)
const staffFormRef = ref(null)

const staffList = ref([])

const filters = reactive({
  search: '',
  role: ''
})

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)

watch(() => [filters.search, filters.role], () => {
  currentPage.value = 1
})

const filteredStaff = computed(() => {
  return staffList.value.filter(s => {
    if (filters.role && s.role !== filters.role) return false
    if (filters.search) {
      const q = filters.search.toLowerCase()
      const cleanQ = q.replace(/\D/g, '')
      const nameMatch = s.full_name.toLowerCase().includes(q)
      const phoneMatch = s.phone ? (
        s.phone.toLowerCase().includes(q) || 
        (cleanQ && s.phone.replace(/\D/g, '').includes(cleanQ))
      ) : false
      const emailMatch = s.email ? s.email.toLowerCase().includes(q) : false
      if (!nameMatch && !phoneMatch && !emailMatch) return false
    }
    return true
  })
})

const paginatedStaff = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredStaff.value.slice(start, end)
})

const form = reactive({
  full_name: '',
  role: '',
  phone: '',
  email: '',
  rate: 0
})

const rules = {
  full_name: [{ required: true, message: 'Введите ФИО сотрудника', trigger: 'blur' }],
  role: [{ required: true, message: 'Выберите основную роль', trigger: 'change' }]
}

// Загрузка сотрудников
const loadStaff = async () => {
  currentPage.value = 1
  loading.value = true
  try {
    const res = await client.get('/api/staff')
    staffList.value = res.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить справочник персонала')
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
    full_name: '',
    role: '',
    phone: '',
    email: '',
    rate: 0
  })
  modalOpen.value = true
}

const openEditModal = (row) => {
  editingId.value = row.staff_id
  Object.assign(form, {
    full_name: row.full_name,
    role: row.role,
    phone: row.phone || '',
    email: row.email || '',
    rate: row.rate || 0
  })
  modalOpen.value = true
}

const handleSubmit = async () => {
  if (!staffFormRef.value) return
  await staffFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        if (editingId.value) {
          await client.put(`/api/staff/${editingId.value}`, form)
          ElMessage.success('Профиль сотрудника обновлен')
        } else {
          await client.post('/api/staff', form)
          ElMessage.success('Сотрудник внесен в реестр')
        }
        modalOpen.value = false
        loadStaff()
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
    `Удалить сотрудника "${row.full_name}" из базы данных ИС?`,
    'Внимание',
    {
      confirmButtonText: 'Да, удалить',
      cancelButtonText: 'Отмена',
      type: 'danger'
    }
  ).then(async () => {
    try {
      await client.delete(`/api/staff/${row.staff_id}`)
      ElMessage.success('Сотрудник успешно удален')
      loadStaff()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка удаления')
    }
  })
}

// РАЗДЕЛ: Назначения на события
const assignmentDrawerOpen = ref(false)
const assignmentsLoading = ref(false)
const selectedEventId = ref('')
const events = ref([])
const assignments = ref([])

const assignForm = reactive({
  staff_id: '',
  role_at_event: '',
  rate: 0
})

const openAssignmentDrawer = async () => {
  assignmentDrawerOpen.value = true
  selectedEventId.value = ''
  assignments.value = []
  try {
    const res = await client.get('/api/events/')
    // Назначаем только на запланированные или подтвержденные события
    events.value = res.data.filter(e => ['planned', 'confirmed'].includes(e.status))
  } catch (error) {
    ElMessage.error('Не удалось загрузить мероприятия')
  }
}

const loadAssignments = async () => {
  if (!selectedEventId.value) return
  assignmentsLoading.value = true
  try {
    const res = await client.get(`/api/events/${selectedEventId.value}/assignments`)
    assignments.value = res.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить назначенных сотрудников')
  } finally {
    assignmentsLoading.value = false
  }
}

const handleAssign = async () => {
  if (!assignForm.staff_id || !assignForm.role_at_event) {
    ElMessage.warning('Заполните ФИО сотрудника и роль на событии')
    return
  }
  try {
    await client.post(`/api/events/${selectedEventId.value}/assignments`, {
      event_id: selectedEventId.value,
      staff_id: assignForm.staff_id,
      role_at_event: assignForm.role_at_event,
      rate: assignForm.rate
    })
    ElMessage.success('Сотрудник назначен на смену!')
    
    // Сбросить форму
    assignForm.staff_id = ''
    assignForm.role_at_event = ''
    assignForm.rate = 0
    
    loadAssignments()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || 'Ошибка назначения')
  }
}

const handleRemoveAssignment = (row) => {
  ElMessageBox.confirm(
    `Снять сотрудника с этого мероприятия?`,
    'Снятие со смены',
    {
      confirmButtonText: 'Да, снять',
      cancelButtonText: 'Отмена',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await client.delete(`/api/events/${selectedEventId.value}/assignments/${row.assignment_id}`)
      ElMessage.success('Сотрудник снят со смены')
      loadAssignments()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Не удалось снять сотрудника')
    }
  })
}

// Вспомогательные
const formatMoney = (value) => {
  if (value === null || value === undefined) return '0.00 ₽'
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB' }).format(value)
}

onMounted(() => {
  loadStaff()
})
</script>

<style scoped>
.staff-page {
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
