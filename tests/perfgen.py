# синтетика размера реального склада: архив 8000, оперативка 40000, МПЗ 7000, сводный 12000
import sqlite3,random,openpyxl,glob,string,sys
random.seed(7)
wb=openpyxl.load_workbook(glob.glob('/mnt/user-data/uploads/06cf4127-*')[0],read_only=True)
ws=wb['КЖ и Вспм Сводная'];rows=[r for r in ws.iter_rows(min_row=3,values_only=True) if r[10]]
mats=list({str(r[10]).strip() for r in rows if r[10]});codes=list({str(r[9]).strip() for r in rows if r[9]})
print(len(mats),len(codes))
rid=lambda:''.join(random.choices(string.ascii_lowercase+string.digits,k=15))
c=sqlite3.connect('pb_data/data.db')
N=int(sys.argv[1]) if len(sys.argv)>1 else 40000
c.executemany("insert into request_archive(id,material,project_code,unit,qty,qty_issued,omts_no,req_date,recipient,status,row_key,search_lc) values(?,?,?,?,?,?,?,?,?,?,?,?)",
  [(rid(),random.choice(mats),random.choice(codes),'т',random.randint(1,50),random.randint(0,10),'Z'+str(i),'2025-01-01','Иванов','',f'pf{i}','') for i in range(8000)])
def var(m): return m+random.choice(['',' ГОСТ 5781-82',' (поставка)',' L=11700'])
c.executemany("insert into oper_rows(id,code,name_proj,name_supp,name_1c,unit,qty,qty_delivered,torg,upd_keys,supplier,object,subobject,search_lc) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
  [(rid(),random.choice(codes),var(random.choice(mats)),var(random.choice(mats)),var(random.choice(mats)),'т',random.randint(1,50),random.randint(0,50),'УПД '+str(i),'|'+str(i%12000)+'|','ООО '+str(i%300),'Объект','','') for i in range(N)])
c.executemany("insert into mpz_stock(id,name,code,unit,qty_end,warehouse,search_lc) values(?,?,?,?,?,?,?)",
  [(rid(),var(random.choice(mats)),'К'+str(i),'т',random.randint(0,30),'Склад','') for i in range(7000)])
c.executemany("insert into ureg(id,number_n,supplier,keeper,recv_date,status,doc_date,gm_no,search_lc) values(?,?,?,?,?,?,?,?,?)",
  [(rid(),str(i),'ООО '+str(i%300),'Петров','2025-02-01','','2025-02-01','ГМ'+str(i),'') for i in range(12000)])
c.commit();print('ok')
