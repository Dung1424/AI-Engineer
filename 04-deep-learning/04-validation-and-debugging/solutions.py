"""Đáp án tham khảo về loss trung bình và chọn epoch."""
import math

def weighted_mean_loss(batch_losses, batch_sizes):
    """Hai list không rỗng, cùng dài; loss hữu hạn >=0, size int dương. Trả mean theo mẫu; sai ValueError."""
    if not batch_losses or len(batch_losses)!=len(batch_sizes) or any(not math.isfinite(value) or value<0 for value in batch_losses) or any(type(size) is not int or size<=0 for size in batch_sizes):
        raise ValueError("Cần loss hữu hạn không âm và số mẫu nguyên dương.")
    return sum(loss*size for loss,size in zip(batch_losses,batch_sizes))/sum(batch_sizes)

def best_epoch_index(validation_losses):
    """List loss hữu hạn >=0, không rỗng. Trả epoch đánh từ 1 có min loss; hòa chọn epoch sớm. Sai ValueError."""
    if not validation_losses or any(not math.isfinite(value) or value<0 for value in validation_losses):
        raise ValueError("Loss validation phải hữu hạn không âm.")
    return min(range(len(validation_losses)),key=validation_losses.__getitem__)+1
