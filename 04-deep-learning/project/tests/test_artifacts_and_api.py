import hashlib
from io import BytesIO
import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from digit_dl.api import create_app
from digit_dl.artifacts import load_checkpoint
from digit_dl.config import MAX_UPLOAD_BYTES
from digit_dl.service import PredictionService

@pytest.mark.parametrize('field,bad_value',[
    ('classes',list(reversed([str(index) for index in range(10)]))),
    ('preprocessing',{'size':64}),('architecture','other'),('torch_version','0.0'),('model_version','unknown')])
def test_checkpoint_metadata_is_checked(checkpoint,field,bad_value):
    payload=torch.load(checkpoint,weights_only=True)
    payload[field]=bad_value
    torch.save(payload,checkpoint)
    with pytest.raises(ValueError): load_checkpoint(checkpoint)

def test_api_matches_offline_and_does_not_change_model(checkpoint,image_bytes):
    before=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    expected=PredictionService(checkpoint).predict_bytes(image_bytes).model_dump()
    with TestClient(create_app(checkpoint)) as client:
        assert client.get('/health').status_code==200
        first=client.post('/predict',files={'file':('sample.png',image_bytes,'image/png')})
        second=client.post('/predict',files={'file':('fake.txt',image_bytes,'text/plain')})
    assert first.status_code==200 and first.json()==expected==second.json()
    assert abs(sum(first.json()['probabilities'].values())-1)<1e-6
    assert before==hashlib.sha256(checkpoint.read_bytes()).hexdigest()

@pytest.mark.parametrize('format,mode',[('JPEG','RGB'),('PNG','RGBA')])
def test_valid_image_formats(checkpoint,format,mode):
    stream=BytesIO()
    Image.new(mode,(32,32),'white').save(stream,format=format)
    with TestClient(create_app(checkpoint)) as client:
        response=client.post('/predict',files={'file':('image',stream.getvalue())})
    assert response.status_code==200

@pytest.mark.parametrize('content',[b'',b'not an image',b'\x89PNG\r\n\x1a\n'])
def test_corrupt_input_rejected(checkpoint,content):
    with TestClient(create_app(checkpoint)) as client:
        response=client.post('/predict',files={'file':('bad.png',content,'image/png')})
    assert response.status_code==422

def test_unsupported_image_rejected(checkpoint):
    stream=BytesIO()
    Image.new('L',(16,16)).save(stream,format='GIF')
    with TestClient(create_app(checkpoint)) as client:
        assert client.post('/predict',files={'file':('x.gif',stream.getvalue())}).status_code==415

def test_byte_limit(checkpoint):
    with TestClient(create_app(checkpoint)) as client:
        assert client.post('/predict',files={'file':('huge',b'x'*(MAX_UPLOAD_BYTES+1))}).status_code==413

def test_pixel_limit(checkpoint):
    stream=BytesIO()
    Image.new('L',(1025,1024)).save(stream,format='PNG')
    with TestClient(create_app(checkpoint)) as client:
        assert client.post('/predict',files={'file':('huge.png',stream.getvalue())}).status_code==413

def test_missing_file(checkpoint):
    with TestClient(create_app(checkpoint)) as client:
        assert client.post('/predict').status_code==422

def test_missing_checkpoint(tmp_path,image_bytes):
    with TestClient(create_app(tmp_path/'missing.pt')) as client:
        assert client.get('/health').status_code==503
        assert client.post('/predict',files={'file':('x.png',image_bytes)}).status_code==503
