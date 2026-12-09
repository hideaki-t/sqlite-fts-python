import os
import sys

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext

try:
    from setuptools.command.bdist_wheel import bdist_wheel
except ImportError:
    from wheel.bdist_wheel import bdist_wheel  # type: ignore


def _shared_lib_suffix() -> str:
    if sys.platform == "win32":
        return ".dll"
    if sys.platform == "darwin":
        return ".dylib"
    return ".so"


class BridgeBuildExt(build_ext):
    """Compile sqlitefts_bridge as a standalone SQLite loadable extension without Python C-API linkage."""

    def get_ext_filename(self, fullname: str) -> str:
        return os.path.join(*fullname.split(".")) + _shared_lib_suffix()

    def build_extension(self, ext: Extension) -> None:
        ext_path = self.get_ext_fullpath(ext.name)
        os.makedirs(os.path.dirname(ext_path), exist_ok=True)
        os.makedirs(self.build_temp, exist_ok=True)

        extra_compile_args = list(ext.extra_compile_args)
        if self.compiler.compiler_type != "msvc":
            extra_compile_args.extend(["-fPIC", "-fvisibility=hidden"])

        objects = self.compiler.compile(
            ext.sources,
            output_dir=self.build_temp,
            include_dirs=list(ext.include_dirs),
            extra_postargs=extra_compile_args,
            debug=self.debug,
        )
        self.compiler.link_shared_object(
            objects,
            ext_path,
            extra_postargs=list(ext.extra_link_args),
            debug=self.debug,
            build_temp=self.build_temp,
        )


class BridgeBdistWheel(bdist_wheel):
    """Tag wheel as py3-none-<platform> since the library has no Python ABI dependency."""

    def get_tag(self) -> tuple[str, str, str]:
        _, _, plat = super().get_tag()
        return ("py3", "none", plat)


setup(
    ext_modules=[Extension("sqlitefts_bridge.sqlitefts_bridge", sources=["src/sqlitefts_bridge.c"])],
    cmdclass={"build_ext": BridgeBuildExt, "bdist_wheel": BridgeBdistWheel},
)
