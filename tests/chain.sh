bash restart.sh >/dev/null 2>&1
# 1.9.46: тестовое облако S3 и «Яндекс Диск» (WebDAV)
pgrep -f 'moto_server' >/dev/null || (cd /home/claude/bk && nohup moto_server -H 127.0.0.1 -p 5000 > moto.log 2>&1 &)
pgrep -f 'rclone serve webdav' >/dev/null || (cd /home/claude/bk && nohup ./rclone serve webdav /home/claude/bk/ydisk --addr 127.0.0.1:5001 --user yduser --pass ydpass12345678 --dir-cache-time 1s > yd.log 2>&1 &)
sleep 2
for t in regress ui_test ui196 ui197 ui198 ui199 ui1910 ui1912 ui1913 ui1914 ui1915 ui1916 ui1917 ui1918 ui1918z ui1919 ui1920 ui1921 ui1922 ui1924 ui1925 ui1926 ui1927 ui1929 ui1930 ui1931 ui1932 ui1933 ui1934 ui1935 ui1936 ui1937 ui1939 ui1940 ui1944 ui1945 ui1946 ui1947 ui1949 ui1950 ui1951 ui1952 ui1954 ui1955 ui1957 ui1958 ui1959 ui1960 ui1961 ui1962 ui1963 ui1964 ui1965 ui1966 ui1967 ui1968 ui1969 ui1970 ui1971 ui1972 ui1973 ui1974 ui1976 ui1977 ui1978 ui1979 ui1980 ui1981 ui1982 ui1983 ui1984 ui1985 ui1986 ui1988 ui1989 ui1990 ui1991 ui1992 ui1994m ui1995 ui1996 ui1997 ui1998 ui1999 ui19100 ui19101 ui19102 ui19103 ui19104 ui19105 ui19106 ui19107 ui19108 ui19109 ui19110 ui19111 ui19112 ui19113 ui19114 ui19115 ui19116 ui19116z ui19120 ui19121 ui19122 ui19123 ui19123k ui19124 ui19125 ui19126 ui19127 ui19128 ui19129 ui19130 ui19131 ui19132 ui19133 ui19134 ui19135 ui19136 ui19137 ui19138 ui19139 ui19140 ui19141; do
  timeout 900 python3 $t.py > o_$t.txt 2>&1; echo "$t: $(grep -E 'passed|ИТОГ' o_$t.txt | tail -1)" >> chain.out
done
echo DONE >> chain.out
