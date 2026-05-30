<template>
  <div class="reports-page">
    <div class="page-header">
      <div>
        <h2>Финансовые и аналитические отчеты</h2>
        <p class="subtitle">Формирование выгрузок по продажам, загруженности залов и финансовым итогам в форматах Excel и PDF</p>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- Карта отчета 1: Финансовый отчет по мероприятию -->
      <el-col :span="12" class="report-col">
        <el-card class="report-card" shadow="hover">
          <div class="report-icon-container fin-color">
            <el-icon><Money /></el-icon>
          </div>
          <div class="report-details">
            <h3>Финансовый итог мероприятия</h3>
            <p>Детальный расчет выручки с билетов, затрат на гонорары артистам, смен персонала и расчет чистой прибыли.</p>
            
            <el-form label-position="top" style="margin-top: 15px;">
              <el-form-item label="Выберите мероприятие:">
                <el-select v-model="finEventId" placeholder="Выберите мероприятие" style="width: 100%" filterable>
                  <el-option 
                    v-for="e in events" 
                    :key="e.event_id" 
                    :label="e.title" 
                    :value="e.event_id" 
                  />
                </el-select>
              </el-form-item>
              
              <div class="btn-group">
                <el-button type="success" icon="Download" @click="downloadReport(`/api/reports/event/${finEventId}/financial?format=xlsx`, `Event_${finEventId}_Financial.xlsx`)" :disabled="!finEventId">
                  Excel (.xlsx)
                </el-button>
                <el-button type="primary" icon="Printer" @click="openHTMLReport(`/api/reports/event/${finEventId}/financial?format=html`)" :disabled="!finEventId">
                  Печать / PDF
                </el-button>
              </div>
            </el-form>
          </div>
        </el-card>
      </el-col>

      <!-- Карта отчета 2: Отчет по продажам билетов -->
      <el-col :span="12" class="report-col">
        <el-card class="report-card" shadow="hover">
          <div class="report-icon-container ticket-color">
            <el-icon><Ticket /></el-icon>
          </div>
          <div class="report-details">
            <h3>Отчет по продажам билетов</h3>
            <p>Сводная статистика продаж по категориям билетов, общему объему реализованных мест и полученной выручке за период.</p>
            
            <el-form label-position="top" style="margin-top: 15px;">
              <el-form-item label="Период проведения мероприятий:">
                <el-date-picker
                  v-model="salesDateRange"
                  type="daterange"
                  range-separator="до"
                  start-placeholder="С"
                  end-placeholder="По"
                  format="DD.MM.YYYY"
                  value-format="YYYY-MM-DD"
                  style="width: 100%"
                />
              </el-form-item>
              
              <div class="btn-group">
                <el-button type="success" icon="Download" @click="downloadReport(salesUrl('xlsx'), 'Tickets_Sales_Report.xlsx')">
                  Excel (.xlsx)
                </el-button>
                <el-button type="primary" icon="Printer" @click="openHTMLReport(salesUrl('html'))">
                  Печать / PDF
                </el-button>
              </div>
            </el-form>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <!-- Карта отчета 3: Загруженность залов -->
      <el-col :span="12" class="report-col">
        <el-card class="report-card" shadow="hover">
          <div class="report-icon-container load-color">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="report-details">
            <h3>Загруженность площадки по месяцам</h3>
            <p>Анализ загрузки концертного зала и малой сцены: количество проведенных мероприятий и средний процент заполняемости мест.</p>
            
            <el-form label-position="top" style="margin-top: 15px;">
              <el-form-item label="Период дат:">
                <el-date-picker
                  v-model="loadDateRange"
                  type="daterange"
                  range-separator="до"
                  start-placeholder="С"
                  end-placeholder="По"
                  format="DD.MM.YYYY"
                  value-format="YYYY-MM-DD"
                  style="width: 100%"
                />
              </el-form-item>
              
              <div class="btn-group">
                <el-button type="success" icon="Download" @click="downloadReport(loadUrl('xlsx'), 'Venue_Load_Report.xlsx')">
                  Excel (.xlsx)
                </el-button>
                <el-button type="primary" icon="Printer" @click="openHTMLReport(loadUrl('html'))">
                  Печать / PDF
                </el-button>
              </div>
            </el-form>
          </div>
        </el-card>
      </el-col>

      <!-- Карта отчета 4: Сводка по артистам -->
      <el-col :span="12" class="report-col">
        <el-card class="report-card" shadow="hover">
          <div class="report-icon-container artist-color">
            <el-icon><User /></el-icon>
          </div>
          <div class="report-details">
            <h3>Аналитический отчет по артистам</h3>
            <p>Статистика выступлений артистов: общее число концертов, средний размер гонорара и дата последнего визита.</p>
            
            <div style="height: 60px; margin-top: 15px; color: #606266; font-size: 14px;">
              Отчет формируется по всей накопленной истории бронирований.
            </div>
            
            <div class="btn-group" style="margin-top: 15px;">
              <el-button type="success" icon="Download" @click="downloadReport('/api/reports/artists?format=xlsx', 'Artists_Performance_Report.xlsx')">
                Excel (.xlsx)
              </el-button>
              <el-button type="primary" icon="Printer" @click="openHTMLReport('/api/reports/artists?format=html')">
                Печать / PDF
              </el-button>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import client from '../api/client'

const events = ref([])
const finEventId = ref('')
const salesDateRange = ref(null)
const loadDateRange = ref(null)

// Загрузка списка мероприятий для финансового отчета
const loadEvents = async () => {
  try {
    const res = await client.get('/api/events/')
    // Позволяем формировать отчет по завершенным или подтвержденным событиям
    events.value = res.data
  } catch (error) {
    ElMessage.error('Не удалось загрузить список мероприятий')
  }
}

// Формирование URL для продаж билетов
const salesUrl = (format) => {
  let url = `/api/reports/sales?format=${format}`
  if (salesDateRange.value) {
    url += `&date_from=${salesDateRange.value[0]}&date_to=${salesDateRange.value[1]}`
  }
  return url
}

// Формирование URL для загруженности залов
const loadUrl = (format) => {
  let url = `/api/reports/venue-load?format=${format}`
  if (loadDateRange.value) {
    url += `&date_from=${loadDateRange.value[0]}&date_to=${loadDateRange.value[1]}`
  }
  return url
}

// Загрузка отчетов как блоб (решает проблему с заголовком Authorization JWT)
const downloadReport = async (url, fileName) => {
  try {
    ElMessage.info('Формирование файла отчета, пожалуйста подождите...')
    const response = await client.get(url, { responseType: 'blob' })
    
    // Создание ссылки для скачивания файла локально
    const blob = new Blob([response.data], { type: response.headers['content-type'] })
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = fileName
    link.click()
    window.URL.revokeObjectURL(link.href)
    
    ElMessage.success('Отчет успешно скачан!')
  } catch (error) {
    ElMessage.error('Произошла ошибка при генерации отчета')
  }
}

// Открытие HTML-версии в новом окне для печати или сохранения в PDF
const openHTMLReport = async (url) => {
  try {
    const response = await client.get(url)
    const newWindow = window.open()
    newWindow.document.write(response.data)
    newWindow.document.close()
  } catch (error) {
    ElMessage.error('Не удалось сформировать отчет в веб-формате')
  }
}

onMounted(() => {
  loadEvents()
})
</script>

<style scoped>
.reports-page {
  padding: 10px;
}
.page-header {
  margin-bottom: 25px;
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
.report-col {
  display: flex;
}
.report-card {
  display: flex;
  flex-direction: row;
  width: 100%;
  border-radius: 8px;
}
:deep(.report-card .el-card__body) {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  width: 100%;
  padding: 20px;
}
.report-icon-container {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 28px;
  margin-right: 20px;
  flex-shrink: 0;
}
.fin-color { background-color: #ecf5ff; color: #409eff; }
.ticket-color { background-color: #fdf6ec; color: #e6a23c; }
.load-color { background-color: #f5f7fa; color: #606266; }
.artist-color { background-color: #f0f9eb; color: #67c23a; }

.report-details {
  flex: 1;
}
.report-details h3 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 18px;
}
.report-details p {
  margin: 0 0 15px 0;
  font-size: 14px;
  color: #909399;
  line-height: 1.5;
}
.btn-group {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}
</style>
