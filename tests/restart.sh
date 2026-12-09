R=${R:-/home/claude/arsenije15/velesstroy1}; pkill -f "pocketbase serve"; for i in $(seq 1 30); do pgrep -f "pocketbase serve" >/dev/null || break; sleep 0.5; done
rm -rf pb_data /dev/shm/vs_pb_data
./pocketbase migrate up --dir pb_data --migrationsDir $R/pb_migrations --hooksDir $R/pb_hooks >/dev/null && ./pocketbase superuser upsert root@t.local Passw0rd1234 --dir pb_data >/dev/null
(VS_SNAP_ANYHOUR=1 VS_SLEEP_NONE=1 nohup ./pocketbase serve --http 127.0.0.1:8099 --dir pb_data --hooksDir $R/pb_hooks --migrationsDir $R/pb_migrations --publicDir $R/pb_public > pb.log 2>&1 &); sleep 3
