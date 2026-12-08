# Nguồn đối chiếu chính thức

Các bài tiếng Việt, bộ số và thứ tự 40 bài được biên soạn cho lộ trình này. Mở đúng nguồn khi cần tra, không cần học trọn tất cả cùng lúc.

| Nguồn | Dùng cho |
| --- | --- |
| [PyTorch Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html) | Tensor, DataLoader, Module, autograd, optimizer và save/load theo quy trình nền. |
| [Autograd](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html) | Graph, requires_grad và gradient tích lũy. |
| [CrossEntropyLoss 2.7](https://docs.pytorch.org/docs/2.7/generated/torch.nn.CrossEntropyLoss.html) | Logits, class-index target, reduction và shape. |
| [Conv2d 2.7](https://docs.pytorch.org/docs/2.7/generated/torch.nn.Conv2d.html) | Cross-correlation, kênh, padding/stride/dilation và output size. |
| [MPS 2.7](https://docs.pytorch.org/docs/2.7/notes/mps.html) | Kiểm tra khả dụng và chuyển tensor/module trên Mac. |
| [Saving/loading](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html) | state_dict, buffer, eval và trạng thái cần để resume. |
| [Transfer tutorial](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html) | Pretrained, thay head và feature extractor/fine-tuning. |
| [ResNet18 torchvision 0.22](https://docs.pytorch.org/vision/0.22/models/generated/torchvision.models.resnet18.html) | Enum weights, input transforms, nguồn và kích thước bộ weights. |
| [torch/vision compatibility](https://github.com/pytorch/vision/blob/main/README.md) và [previous versions](https://pytorch.org/get-started/previous-versions/) | Cặp torch 2.7.1 / torchvision 0.22.1 và Python hỗ trợ. |
| [load_digits](https://scikit-learn.org/1.6/modules/generated/sklearn.datasets.load_digits.html) | Nguồn, shape và phạm vi bộ chữ số nhỏ. |
| [FastAPI upload](https://fastapi.tiangolo.com/tutorial/request-files/) | UploadFile và multipart; giới hạn triển khai còn cần tầng HTTP phù hợp. |

Tài liệu tutorial có thể thay đổi theo phiên bản hiện hành. API chính trong code đã chạy với bộ ghi tại [ENVIRONMENT.md](ENVIRONMENT.md); khi đổi phiên bản, đối chiếu lại tài liệu đúng phiên bản và chạy test. Không gọi các phiên bản pin là mới nhất.
