"""Đối chiếu các phép không giám sát trên dữ liệu nhỏ."""
import numpy as np
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest

def main():
    values = np.array([[1.], [2.], [8.], [9.]])
    model = KMeans(n_clusters=2, n_init=10, random_state=42).fit(values)
    print("KMeans, tâm:", np.sort(model.cluster_centers_.ravel()).tolist(), "; nhãn:", model.labels_.tolist())
    print("DBSCAN:", DBSCAN(eps=.15, min_samples=2).fit_predict([[0.], [.1], [.2], [5.]]).tolist())
    points = np.array([[1., 1.], [2., 2.], [3., 3.]])
    pca = PCA(n_components=1).fit(points)
    print("PCA, tọa độ 1D:", pca.transform(points).round(6).ravel().tolist(), "; tỷ lệ variance:", pca.explained_variance_ratio_.tolist())
    detector = IsolationForest(contamination=.25, random_state=42).fit([[0.], [.1], [.2], [20.]])
    print("IsolationForest, nhãn 1/-1:", detector.predict([[0.], [.1], [.2], [20.]]).tolist())
    print("Mã cụm có thể hoán vị; nhãn bất thường không phải nhãn nghiệp vụ đã xác nhận.")

if __name__ == "__main__":
    main()
