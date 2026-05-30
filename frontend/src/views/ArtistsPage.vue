<template>
  <div class="artists-page">
    <div class="page-header">
      <div>
        <h2>Управление артистами</h2>
        <p class="subtitle">База данных артистов, контакты, музыкальные жанры и технические райдеры</p>
      </div>
      <el-button type="primary" icon="Plus" @click="openCreateModal" v-if="canEdit">
        Добавить артиста
      </el-button>
    </div>

    <!-- Фильтры -->
    <el-card class="filter-card" shadow="never" style="margin-bottom: 20px; border-radius: 8px;">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="Поиск">
          <el-input v-model="filters.search" placeholder="Поиск по имени/названию..." clearable style="width: 250px" />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Таблица артистов -->
    <el-card shadow="never" class="table-card">
      <el-table :data="paginatedArtists" v-loading="loading" style="width: 100%" border>
        <el-table-column prop="name" label="Имя / Название группы" min-width="180" />
        <el-table-column prop="genre" label="Жанр" width="150" />
        <el-table-column prop="contact_name" label="Контактное лицо" min-width="150" />
        <el-table-column prop="contact_phone" label="Телефон" width="150" />
        <el-table-column prop="contact_email" label="Email" min-width="180" />
        <el-table-column prop="description" label="Описание" min-width="200" show-overflow-tooltip />
        
        <el-table-column label="Действия" width="220" fixed="right" align="center">
          <template #default="scope">
            <el-button-group>
              <el-button 
                type="info" 
                size="small" 
                icon="Document" 
                @click="viewRider(scope.row)"
              >
                Райдер
              </el-button>
              
              <el-button 
                type="primary" 
                size="small" 
                icon="Edit" 
                @click="openEditModal(scope.row)"
                v-if="canEdit"
              >
                Редакт.
              </el-button>
              
              <el-button 
                type="danger" 
                size="small" 
                icon="Delete" 
                @click="handleDelete(scope.row)"
                v-if="canEdit"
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
          :total="filteredArtists.length"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- Модальное окно создания / редактирования -->
    <el-dialog
      v-model="modalOpen"
      :title="editingId ? 'Редактирование карточки артиста' : 'Добавление артиста в базу'"
      width="500px"
      destroy-on-close
    >
      <el-form :model="form" :rules="rules" ref="artistFormRef" label-position="top">
        <el-form-item label="Имя артиста / Название группы" prop="name">
          <el-input v-model="form.name" placeholder="Введите название или имя" />
        </el-form-item>
        
        <el-form-item label="Жанр" prop="genre">
          <el-input v-model="form.genre" placeholder="Например: Рок, Поп, Техно" />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="Контактное лицо" prop="contact_name">
              <el-input v-model="form.contact_name" placeholder="Имя представителя" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Телефон для связи" prop="contact_phone">
              <el-input v-model="form.contact_phone" placeholder="+7-999-000-00-00" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="Email" prop="contact_email">
          <el-input v-model="form.contact_email" placeholder="example@mail.com" />
        </el-form-item>
        
        <el-form-item label="Описание / Биография" prop="description">
          <el-input v-model="form.description" type="textarea" rows="3" placeholder="Дополнительная информация об артисте" />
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

    <!-- Drawer для просмотра технического райдера -->
    <el-drawer
      v-model="riderDrawerOpen"
      :title="`Технический райдер: ${selectedArtist?.name}`"
      size="450px"
      destroy-on-close
    >
      <div v-if="riderLoading" v-loading="true" style="height: 100px;"></div>
      <div v-else-if="riderData">
        <div class="rider-section">
          <h3>Требования к оборудованию:</h3>
          <p class="rider-requirements">{{ riderData.requirements }}</p>
        </div>
        
        <div class="rider-section" v-if="riderData.rider_equipments && riderData.rider_equipments.length > 0">
          <h3>Необходимое звуковое/световое оборудование:</h3>
          <el-table :data="riderData.rider_equipments" size="small" border>
            <el-table-column prop="equipment_name" label="Оборудование" />
            <el-table-column prop="quantity" label="Кол-во" width="80" align="center" />
            <el-table-column label="Статус" width="100" align="center">
              <template #default="scope">
                <el-tag :type="scope.row.is_provided ? 'success' : 'warning'">
                  {{ scope.row.is_provided ? 'Предоставлено' : 'Ожидает' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
      <el-empty v-else description="Технический райдер не заполнен. Добавьте его на странице бронирований." />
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
const editingId = ref(null)
const artistFormRef = ref(null)

const artists = ref([])

const filters = reactive({
  search: ''
})

// Пагинация
const currentPage = ref(1)
const pageSize = ref(25)

watch(() => filters.search, () => {
  currentPage.value = 1
})

const filteredArtists = computed(() => {
  return artists.value.filter(a => {
    if (!filters.search) return true
    const q = filters.search.toLowerCase()
    const cleanQ = q.replace(/\D/g, '')
    const nameMatch = a.name.toLowerCase().includes(q)
    const genreMatch = a.genre ? a.genre.toLowerCase().includes(q) : false
    const contactNameMatch = a.contact_name ? a.contact_name.toLowerCase().includes(q) : false
    const phoneMatch = a.contact_phone ? (
      a.contact_phone.toLowerCase().includes(q) || 
      (cleanQ && a.contact_phone.replace(/\D/g, '').includes(cleanQ))
    ) : false
    const emailMatch = a.contact_email ? a.contact_email.toLowerCase().includes(q) : false
    return nameMatch || genreMatch || contactNameMatch || phoneMatch || emailMatch
  })
})

const paginatedArtists = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredArtists.value.slice(start, end)
})

const form = reactive({
  name: '',
  genre: '',
  contact_name: '',
  contact_phone: '',
  contact_email: '',
  description: ''
})

const rules = {
  name: [{ required: true, message: 'Введите имя артиста или группы', trigger: 'blur' }]
}

// Загрузка артистов
const loadArtists = async () => {
  currentPage.value = 1
  loading.value = true
  try {
    const response = await client.get('/api/artists/')
    artists.value = response.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить список артистов')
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
    genre: '',
    contact_name: '',
    contact_phone: '',
    contact_email: '',
    description: ''
  })
  modalOpen.value = true
}

const openEditModal = (row) => {
  editingId.value = row.artist_id
  Object.assign(form, {
    name: row.name,
    genre: row.genre || '',
    contact_name: row.contact_name || '',
    contact_phone: row.contact_phone || '',
    contact_email: row.contact_email || '',
    description: row.description || ''
  })
  modalOpen.value = true
}

const handleSubmit = async () => {
  if (!artistFormRef.value) return
  await artistFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        if (editingId.value) {
          await client.put(`/api/artists/${editingId.value}`, form)
          ElMessage.success('Карточка артиста успешно обновлена')
        } else {
          await client.post('/api/artists/', form)
          ElMessage.success('Артист успешно добавлен')
        }
        modalOpen.value = false
        loadArtists()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || 'Ошибка при сохранении данных')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm(
    `Вы действительно хотите удалить артиста "${row.name}"?`,
    'Внимание',
    {
      confirmButtonText: 'Да, удалить',
      cancelButtonText: 'Отмена',
      type: 'danger'
    }
  ).then(async () => {
    try {
      await client.delete(`/api/artists/${row.artist_id}`)
      ElMessage.success('Артист успешно удален')
      loadArtists()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || 'Ошибка удаления')
    }
  })
}

// Работа с райдерами
const riderDrawerOpen = ref(false)
const riderLoading = ref(false)
const selectedArtist = ref(null)
const riderData = ref(null)

const viewRider = async (artist) => {
  selectedArtist.value = artist
  riderDrawerOpen.value = true
  riderLoading.value = true
  riderData.value = null
  try {
    const res = await client.get(`/api/artists/${artist.artist_id}/rider`)
    riderData.value = res.data
  } catch (error) {
    // 404 означает отсутствие райдера
    riderData.value = null
  } finally {
    riderLoading.value = false
  }
}

onMounted(() => {
  loadArtists()
})
</script>

<style scoped>
.artists-page {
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
.rider-section {
  margin-bottom: 25px;
}
.rider-section h3 {
  margin-top: 0;
  color: #1e3c72;
  font-size: 16px;
  border-bottom: 1px solid #eee;
  padding-bottom: 5px;
}
.rider-requirements {
  font-family: inherit;
  white-space: pre-wrap;
  color: #606266;
  line-height: 1.6;
  background-color: #f8f9fa;
  padding: 15px;
  border-radius: 6px;
  border-left: 4px solid #1e3c72;
}
</style>
