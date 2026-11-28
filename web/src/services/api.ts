const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api/v1'
export const api = async (path: string, options: RequestInit = {}) => {
  const token = localStorage.getItem('bookstore_token')
  const headers = new Headers(options.headers || {})
  if (!(options.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) { const payload = await res.json().catch(() => ({})); throw new Error(payload.detail || `HTTP ${res.status}`) }
  return res.status === 204 ? null : res.json()
}
export const demoBooks = [
 {id:1,cover_lookup_isbn:"9780156012195",isbn:'9785171186805',title:'Маленький принц',subtitle:'',description:'Трогательная история о дружбе, любви и том, что действительно важно. Книга, к которой возвращаются в любом возрасте.',publication_year:1943,pages:96,language:'Русский',cover_url:'',price:590,stock_quantity:14,is_active:true,authors:[{id:1,full_name:'Антуан де Сент-Экзюпери'}],categories:[{id:1,name:'Классика'}]},
 {id:2,cover_lookup_isbn:"9780143128529",isbn:'9785699877235',title:'Мастер и Маргарита',subtitle:'',description:'Роман о любви, свободе, добре и зле, где реальность переплетается с фантастикой.',publication_year:1967,pages:480,language:'Русский',cover_url:'',price:740,stock_quantity:8,is_active:true,authors:[{id:2,full_name:'Михаил Булгаков'}],categories:[{id:1,name:'Классика'}]},
 {id:3,cover_lookup_isbn:"9780441172719",isbn:'9785041177235',title:'Дюна',subtitle:'',description:'Эпическая история о власти, судьбе и пустынной планете Арракис.',publication_year:1965,pages:720,language:'Русский',cover_url:'',price:890,stock_quantity:5,is_active:true,authors:[{id:3,full_name:'Фрэнк Герберт'}],categories:[{id:2,name:'Фантастика'}]},
 {id:4,cover_lookup_isbn:"9780451524935",isbn:'9785171456345',title:'1984',subtitle:'',description:'Классическая антиутопия о мире тотального контроля и личной свободе.',publication_year:1949,pages:320,language:'Русский',cover_url:'',price:620,stock_quantity:11,is_active:true,authors:[{id:4,full_name:'Джордж Оруэлл'}],categories:[{id:3,name:'Антиутопия'}]},
 {id:5,cover_lookup_isbn:"9780143058144",isbn:'9785389112345',title:'Преступление и наказание',subtitle:'',description:'Психологический роман о нравственном выборе, совести и искуплении.',publication_year:1866,pages:608,language:'Русский',cover_url:'',price:680,stock_quantity:7,is_active:true,authors:[{id:5,full_name:'Фёдор Достоевский'}],categories:[{id:1,name:'Классика'}]},
 {id:6,cover_lookup_isbn:"9781451678199",isbn:'9785041123456',title:'Вино из одуванчиков',subtitle:'',description:'Лето, детство и маленькие открытия, которые превращаются в целую жизнь.',publication_year:1957,pages:320,language:'Русский',cover_url:'',price:550,stock_quantity:9,is_active:true,authors:[{id:6,full_name:'Рэй Брэдбери'}],categories:[{id:4,name:'Фантастика'}]},
 {id:7,cover_lookup_isbn:"9780553212419",isbn:'9785001234567',title:'Шерлок Холмс. Собрание рассказов',subtitle:'',description:'Загадочные дела, дедукция и атмосфера викторианского Лондона.',publication_year:1892,pages:420,language:'Русский',cover_url:'',price:790,stock_quantity:4,is_active:true,authors:[{id:7,full_name:'Артур Конан Дойл'}],categories:[{id:5,name:'Детектив'}]},
 {id:8,cover_lookup_isbn:"9780544003415",isbn:'9785171234567',title:'Властелин колец',subtitle:'',description:'Большое путешествие по Средиземью, где дружба и мужество меняют судьбу мира.',publication_year:1954,pages:1100,language:'Русский',cover_url:'',price:1290,stock_quantity:3,is_active:true,authors:[{id:8,full_name:'Джон Р. Р. Толкин'}],categories:[{id:2,name:'Фэнтези'}]}
]
