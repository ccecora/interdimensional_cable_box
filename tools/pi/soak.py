# Runs on the Pi: plays FOLDER with ~/bin/tv.sh for SECONDS and logs frames shown and health.
# Usage: python3 soak.py FOLDER SECONDS. Plane ids 84/96 are from this Pi; see docs/pi-setup.md section 4.
import subprocess, os, struct, fcntl, time, sys, glob, re
fd=os.open('/dev/dri/card0',os.O_RDWR)
def io(nr,b): fcntl.ioctl(fd,(3<<30)|(len(b)<<16)|(0x64<<8)|nr,b); return b
fcntl.ioctl(fd,(1<<30)|(16<<16)|(0x64<<8)|0x0d,struct.pack('QQ',2,1))
try: fcntl.ioctl(fd,(0x64<<8)|0x1f)
except OSError: pass
fb=lambda p: struct.unpack('IIIIIIQ',io(0xb6,bytearray(struct.pack('IIIIIIQ',p,0,0,0,0,0,0))))[2]
sh=lambda c: subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
p=subprocess.Popen([os.path.expanduser('~/bin/tv.sh'),sys.argv[1]],stdin=subprocess.DEVNULL)
try:
    time.sleep(15); end=time.time()+float(sys.argv[2])
    while time.time()<end and p.poll() is None:
        last=fb(84); n=0; g=0; t=t0=time.time()
        while time.time()-t0<5:
            x=fb(84); now=time.time()
            if x!=last: g=max(g,now-t); t=now; last=x; n+=1
            time.sleep(.005)
        mi=open('/proc/meminfo').read(); m=lambda k:int(re.search(k+r':\s+(\d+)',mi)[1])//1024
        print(time.strftime('%H:%M:%S'),'shown %.1f/s gap %dms'%(n/5,g*1000),'layers',fb(84)>0,fb(96)>0,'avail %dMB cma %dMB'%(m('MemAvailable'),m('CmaFree')),sh('vcgencmd get_throttled'),sh('vcgencmd measure_temp'),sh("dmesg 2>/dev/null | tail -1")[:110],flush=True)
        time.sleep(10)
finally:
    print('player exit code',p.poll()); p.terminate(); p.wait(10)
