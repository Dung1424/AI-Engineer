"""Chọn epoch bằng validation, rồi chấm test đúng một phương án đã chốt."""
import argparse
from pathlib import Path
import platform
import time
import numpy as np
import sklearn
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from digit_dl.artifacts import save_checkpoint
from digit_dl.config import ARCHITECTURE, CLASSES, MODEL_VERSION, OUTPUT_DIR, PREPROCESSING, SEED
from digit_dl.data import DigitDataset, load_splits, make_loader
from digit_dl.engine import evaluate, fit_model
from digit_dl.evaluation import classification_report
from digit_dl.models import TinyCNN
from digit_dl.reporting import write_plots, write_reports
from digit_dl.runtime import choose_device, seed_everything

def train_model(output_dir=OUTPUT_DIR, epochs=12, device_name="cpu", plots=True):
    started=time.perf_counter()
    seed_everything(SEED)
    torch.set_num_threads(1)
    device=choose_device(device_name)
    splits=load_splits()
    datasets={name:DigitDataset(splits.images,splits.labels,getattr(splits,name)) for name in ["train","validation","test"]}
    model=TinyCNN().to(device)
    history,best_epoch=fit_model(model,make_loader(datasets["train"],shuffle=True),make_loader(datasets["validation"]),device,epochs=epochs)
    # Baseline mạnh hơn đoán hằng: cùng split, chỉ fit trên train, cấu hình cố định từ trước.
    flat=splits.images.reshape(len(splits.labels),-1)
    linear=make_pipeline(StandardScaler(),LogisticRegression(C=1.0,max_iter=1000,random_state=SEED))
    linear.fit(flat[splits.train],splits.labels[splits.train])
    majority=int(np.bincount(splits.labels[splits.train],minlength=10).argmax())
    # Đến đây mới đọc kết quả test; không chọn lại epoch/C/kiến trúc từ metric này.
    test_loss,actual,probabilities=evaluate(model,make_loader(datasets["test"]),device)
    prior=np.zeros_like(probabilities)
    prior[:,majority]=1
    report={"model_version":MODEL_VERSION,"selected_epoch":best_epoch,"selection_metric":"validation_loss",
            "architecture":ARCHITECTURE,"classes":CLASSES,
            "hyperparameters":{"optimizer":"Adam","learning_rate":0.001,"batch_size":64,"dropout":0.1,"num_workers":0},
            "epochs_run":epochs,"seed":SEED,"device":str(device),"dataset_sha256":splits.dataset_sha256,
            "sizes":{name:len(getattr(splits,name)) for name in datasets},"preprocessing":PREPROCESSING,
            "parameter_count":sum(value.numel() for value in model.parameters()),"test_loss":test_loss,
            "test":classification_report(actual,probabilities),"majority_baseline_test":classification_report(actual,prior),
            "logistic_baseline_test":classification_report(actual,linear.predict_proba(flat[splits.test])),
            "versions":{"python":platform.python_version(),"torch":str(torch.__version__),"numpy":np.__version__,"sklearn":sklearn.__version__},
            "duration_seconds":time.perf_counter()-started}
    predicted=probabilities.argmax(axis=1)
    errors=[{"sample_id":int(index),"actual_label":int(truth),"predicted_label":int(prediction),"predicted_probability":float(scores.max())}
            for index,truth,prediction,scores in zip(splits.test,actual,predicted,probabilities) if truth!=prediction]
    report["test_error_count"]=len(errors)
    write_reports(output_dir,report,history,splits,errors)
    save_checkpoint(Path(output_dir)/"model.pt",model,best_epoch)
    if plots:
        write_plots(output_dir,history,report)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT_DIR)
    parser.add_argument("--epochs",type=int,default=12)
    parser.add_argument("--device",choices=["cpu","mps","cuda","auto"],default="cpu")
    parser.add_argument("--no-plots",action="store_true")
    args=parser.parse_args()
    if args.epochs<1:
        parser.error("Số epoch phải dương.")
    report=train_model(args.output,args.epochs,args.device,not args.no_plots)
    print("Thiết bị:",report["device"],"; epoch chọn:",report["selected_epoch"])
    print(f"Test CNN accuracy={report['test']['accuracy']:.4f}; macro F1={report['test']['macro_f1']:.4f}")
    print(f"Baseline logistic accuracy={report['logistic_baseline_test']['accuracy']:.4f}; đoán lớp phổ biến={report['majority_baseline_test']['accuracy']:.4f}")
    print("Số lỗi test:",report["test_error_count"],"; kết quả:",args.output.resolve())
    return 0

if __name__=="__main__":
    raise SystemExit(main())
