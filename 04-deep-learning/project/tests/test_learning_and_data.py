import copy
from io import BytesIO
import numpy as np
import pytest
import torch
from torch import nn
from torch.utils.data import TensorDataset
from digit_dl.data import DigitDataset, load_splits, make_loader
from digit_dl.engine import evaluate, fit_model, train_epoch
from digit_dl.evaluation import classification_report
from digit_dl.models import TinyCNN
from digit_dl.preprocessing import decode_image, digit_to_image
from digit_dl.transfer import build_transfer_model, set_head_training_mode

def test_split_is_disjoint_and_complete():
    splits=load_splits()
    groups=[set(getattr(splits,name)) for name in ['train','validation','test']]
    assert list(map(len,groups))==[1077,360,360]
    assert not groups[0]&groups[1] and not groups[0]&groups[2] and not groups[1]&groups[2]
    assert set.union(*groups)==set(range(1797))
    np.testing.assert_array_equal(splits.train,load_splits().train)

def test_api_transform_is_same_as_dataset():
    splits=load_splits()
    index=splits.test[0]
    dataset=DigitDataset(splits.images,splits.labels,np.array([index]))
    stream=BytesIO()
    digit_to_image(splits.images[index]).save(stream,format='PNG')
    tensor=decode_image(stream.getvalue())
    torch.testing.assert_close(tensor,dataset[0][0],rtol=0,atol=0)
    assert tensor.shape==(1,32,32) and tensor.dtype==torch.float32
    assert -1<=tensor.min()<=tensor.max()<=1

def test_gradient_matches_hand_calculation():
    weight=torch.tensor(1.,requires_grad=True)
    bias=torch.tensor(0.,requires_grad=True)
    loss=(weight*2+bias-5)**2
    loss.backward()
    assert weight.grad.item()==-12 and bias.grad.item()==-6

def test_evaluate_keeps_parameters_and_buffers():
    model=nn.Sequential(nn.Flatten(),nn.Linear(4,4),nn.BatchNorm1d(4),nn.Dropout(.5),nn.Linear(4,2))
    dataset=TensorDataset(torch.randn(5,1,2,2),torch.tensor([0,1,0,1,0]))
    before=copy.deepcopy(model.state_dict())
    first=evaluate(model,make_loader(dataset,batch_size=3),torch.device('cpu'))
    second=evaluate(model,make_loader(dataset,batch_size=3),torch.device('cpu'))
    for key,value in model.state_dict().items():
        torch.testing.assert_close(value,before[key],rtol=0,atol=0)
    np.testing.assert_array_equal(first[2],second[2])
    assert first[0]==pytest.approx(nn.functional.cross_entropy(model(dataset.tensors[0]),dataset.tensors[1]).item())

def test_train_step_changes_weights():
    torch.manual_seed(1)
    model=TinyCNN()
    dataset=TensorDataset(torch.randn(3,1,32,32),torch.tensor([0,1,2]))
    before=model.classifier[-1].weight.detach().clone()
    train_epoch(model,make_loader(dataset),torch.optim.SGD(model.parameters(),lr=.01),torch.device('cpu'))
    assert not torch.equal(before,model.classifier[-1].weight)

def test_best_epoch_uses_validation_and_keeps_copy(monkeypatch):
    model=nn.Linear(1,1,bias=False)
    values=iter([3.,1.,2.])
    def fake_train(current,*args):
        with torch.no_grad(): current.weight.add_(1)
        return 5.
    def fake_evaluate(*args):
        return next(values),np.array([0]),np.array([[1.,0.]])
    monkeypatch.setattr('digit_dl.engine.train_epoch',fake_train)
    monkeypatch.setattr('digit_dl.engine.evaluate',fake_evaluate)
    initial=model.weight.detach().clone()
    history,epoch=fit_model(model,None,None,torch.device('cpu'),epochs=3)
    assert epoch==2 and len(history)==3
    torch.testing.assert_close(model.weight,initial+2)

def test_metric_has_all_ten_classes():
    probabilities=np.eye(10)[[0,1,0]]
    report=classification_report([0,1,2],probabilities)
    assert report['accuracy']==pytest.approx(2/3)
    assert len(report['per_class'])==10
    assert sum(map(sum,report['confusion_matrix']))==3

def test_frozen_backbone_and_batchnorm_do_not_change():
    model,weights=build_transfer_model(pretrained=False)
    assert weights is None
    set_head_training_mode(model)
    assert not model.layer1[0].bn1.training and model.fc.training
    assert all(not parameter.requires_grad for name,parameter in model.named_parameters() if not name.startswith('fc.'))
    before={name:value.clone() for name,value in model.state_dict().items()}
    optimizer=torch.optim.SGD(model.fc.parameters(),lr=.01)
    optimizer.zero_grad(set_to_none=True)
    loss=nn.CrossEntropyLoss()(model(torch.randn(2,3,64,64)),torch.tensor([0,1]))
    loss.backward()
    optimizer.step()
    assert not torch.equal(before['fc.weight'],model.fc.weight)
    for name,value in model.state_dict().items():
        if not name.startswith('fc.'):
            torch.testing.assert_close(value,before[name],rtol=0,atol=0)
