"""Create a genuine no-special-direction receipt in an isolated fixture."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"skill/framewright/scripts"))
from direction_intake import BRIEF, SOURCE, RECEIPT, derive, expected, write


def sample(folder, scope="sample/v1/S1/G1/T1"):
    root = Path(folder)
    (root/SOURCE).write_text("A quiet scene in a train station.", encoding="utf-8")
    write(root/BRIEF,derive(root,"/".join(scope.split("/")[:2]),"none",{}),None)
    write(root/RECEIPT,expected(root,scope),None)


if __name__=="__main__":
    sample(sys.argv[1])
