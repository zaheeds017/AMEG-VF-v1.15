"""Run with Python 3.12. Local access only by default."""
import os
import threading
import webbrowser
import uvicorn
if __name__ == "__main__":
    from model_setup import ensure_models
    ensure_models()
from app.main import api

if __name__=='__main__':
    port=int(os.environ.get('CLAIMTRACE_PORT',os.getenv('AMEG_PORT','8765')))
    address=f'http://127.0.0.1:{port}'
    print('Open ClaimTrace at',address,'| Stop with Ctrl+C')
    if not os.getenv('CLAIMTRACE_NO_BROWSER',os.getenv('AMEG_NO_BROWSER')):
        threading.Timer(1.2,webbrowser.open,args=(address,)).start()
    uvicorn.run(api,host='127.0.0.1',port=port)
