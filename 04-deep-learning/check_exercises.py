"""Kiểm tra bài code theo phần; không tự đánh dấu tiến độ lý thuyết."""
import argparse
import importlib.util
import math
from pathlib import Path
import torch
from torch import nn

ROOT=Path(__file__).resolve().parent
MODULES={'01':'01-neurons-and-networks','02':'02-tensors-and-pytorch','03':'03-autograd-and-training',
         '04':'04-validation-and-debugging','05':'05-images-and-cnn','06':'06-transfer-learning',
         '07':'07-image-project','08':'08-serving-and-next-steps'}

def close(actual,expected):
    assert math.isclose(actual,expected,rel_tol=1e-7,abs_tol=1e-7),f'Nhận {actual}, cần gần {expected}.'

def rejects(function,*args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError('Đầu vào sai cần báo ValueError theo docstring.')

def check_01(module):
    close(module.neuron_value([2,3],[.5,-1],1),0)
    close(module.neuron_value([4,1],[.5,-1],1),2)
    assert module.parameter_count([4,3,2])==23
    rejects(module.neuron_value,[1],[1,2],0)
    rejects(module.neuron_value,[math.nan],[1],0)
    rejects(module.parameter_count,[2,0,1])

def check_02(module):
    tensor=module.as_feature_tensor([[1,2],[3,4]])
    assert tensor.shape==(2,2) and tensor.dtype==torch.float32 and tensor.device.type=='cpu'
    flattened=module.flatten_batch(torch.arange(24).reshape(2,3,2,2))
    assert flattened.shape==(2,12) and flattened[1,-1].item()==23
    rejects(module.as_feature_tensor,[1,2])
    rejects(module.as_feature_tensor,[[math.inf]])
    rejects(module.flatten_batch,torch.ones(3))

def check_03(module):
    gradients=module.scalar_gradients(2,5,1,0)
    close(gradients['weight'],-12)
    close(gradients['bias'],-6)
    close(module.sgd_update(1,-12,.05),1.6)
    close(module.scalar_gradients(0,3,2,1)['weight'],0)
    rejects(module.scalar_gradients,math.nan,1,1,1)
    rejects(module.sgd_update,1,2,0)

def check_04(module):
    close(module.weighted_mean_loss([1,5],[4,1]),1.8)
    assert module.best_epoch_index([.8,.5,.6,.7])==2
    assert module.best_epoch_index([.5,.5,.7])==1
    rejects(module.weighted_mean_loss,[1],[0])
    rejects(module.best_epoch_index,[])
    rejects(module.best_epoch_index,[math.nan])

def check_05(module):
    assert module.conv_output_size(32,3,1,1)==32
    assert module.conv_output_size(7,3,2)==3
    assert module.conv_output_size(7,3,1,0,2)==3
    torch.testing.assert_close(module.max_pool_2d([[1,4,2,0],[2,3,5,1],[0,6,1,7],[4,2,3,0]]),torch.tensor([[4.,5.],[6.,7.]]))
    rejects(module.conv_output_size,2,5)
    rejects(module.conv_output_size,4,2,0)
    rejects(module.max_pool_2d,[[1]],2)

def check_06(module):
    class SmallNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.body=nn.Sequential(nn.Linear(4,4),nn.BatchNorm1d(4))
            self.fc=nn.Linear(4,2)
    model=SmallNet()
    result=module.configure_head_only(model,3)
    assert result is model and model.fc.in_features==4 and model.fc.out_features==3
    assert all(not parameter.requires_grad for parameter in model.body.parameters())
    assert all(parameter.requires_grad for parameter in model.fc.parameters())
    assert not model.body.training and not model.body[1].training and model.fc.training
    rejects(module.configure_head_only,nn.Linear(2,2),3)

def check_07(module):
    good={'train':[0,1,2],'validation':[3],'test':[4]}
    assert module.check_disjoint_splits(good,5) is True
    rejects(module.check_disjoint_splits,{**good,'test':[3]},5)
    rejects(module.check_disjoint_splits,{**good,'train':[0,0,1,2]},5)
    rejects(module.check_disjoint_splits,{**good,'test':[5]},5)

def check_08(module):
    scores=module.probabilities_from_logits([[1000,1001],[0,0]])
    close(scores[0][1],1/(1+math.exp(-1)))
    close(sum(scores[1]),1)
    close(scores[1][0],.5)
    rejects(module.probabilities_from_logits,[1,2])
    rejects(module.probabilities_from_logits,[[math.nan,0]])
    probabilities={str(index):(.55 if index==3 else .05) for index in range(10)}
    payload={'label':'3','predicted_probability':.55,'probabilities':probabilities,'model_version':'v1'}
    assert module.validate_response(payload)==payload
    rejects(module.validate_response,{**payload,'label':'2'})
    rejects(module.validate_response,{**payload,'predicted_probability':math.nan})
    rejects(module.validate_response,{**payload,'model_version':''})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    selection=parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--module',choices=MODULES)
    selection.add_argument('--all',action='store_true')
    parser.add_argument('--source',choices=['exercises','solutions'],default='exercises')
    args=parser.parse_args()
    torch.set_num_threads(1)
    if args.source=='solutions': print('Đang kiểm tra đáp án tham khảo; không tự hoàn thành tiến độ của người học.')
    selected=list(MODULES) if args.all else [args.module]
    passed=0
    for number in selected:
        try:
            path=ROOT/MODULES[number]/f'{args.source}.py'
            specification=importlib.util.spec_from_file_location(f'dl_{number}_{args.source}',path)
            module=importlib.util.module_from_spec(specification)
            specification.loader.exec_module(module)
            globals()[f'check_{number}'](module)
        except NotImplementedError as exc:
            print(f'CHƯA XONG | Phần {number}: {exc}')
        except Exception as exc:
            print(f'CẦN SỬA | Phần {number}: {type(exc).__name__}: {exc}')
        else:
            print(f'ĐẠT | Phần {number}: {MODULES[number]}')
            passed+=1
    print(f'Kết quả: {passed}/{len(selected)} phần đạt kiểm tra code.')
    return 0 if passed==len(selected) else 1

if __name__=='__main__': raise SystemExit(main())
