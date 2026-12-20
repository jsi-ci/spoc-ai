from model import chromosome, masks
from record import start
from verify import check

base = [[1.05, 0, 0, 0], [1.7, 0, 0, 0], [3.6, 0, 0, 0], [7, 0, 0, 0]]
if __name__ == "__main__":
    start()
    check(chromosome(masks(base)[0]), "base")
