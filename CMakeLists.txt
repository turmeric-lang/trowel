cmake_minimum_required(VERSION 3.24)

file(READ "${CMAKE_SOURCE_DIR}/VERSION" TROWEL_VERSION_RAW)
string(STRIP "${TROWEL_VERSION_RAW}" TROWEL_VERSION)

project(trowel
    VERSION ${TROWEL_VERSION}
    DESCRIPTION "Trowel — a native editor for turmeric"
    LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_AUTOUIC ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets Network Concurrent)

qt_standard_project_setup()

include(${CMAKE_SOURCE_DIR}/cmake/scintilla_qt.cmake)

qt_add_resources(TROWEL_RESOURCES resources/resources.qrc)

add_library(trowel_lib STATIC
    src/app/directory_view.cpp
    src/app/directory_view.h
    src/app/docs_pack.cpp
    src/app/docs_pack.h
    src/app/docs_view.cpp
    src/app/docs_view.h
    src/app/icon_font.cpp
    src/app/icon_font.h
    src/app/main_window.cpp
    src/app/main_window.h
    src/app/document_state.cpp
    src/app/document_state.h
    src/app/settings.cpp
    src/app/settings.h
    src/app/repl_pane.cpp
    src/app/repl_pane.h
    src/app/single_instance.cpp
    src/app/single_instance.h
    src/app/tab_bar.cpp
    src/app/tab_bar.h
    src/app/tab_content.h
    src/app/trowel_application.cpp
    src/app/trowel_application.h
    src/app/window_manager.cpp
    src/app/window_manager.h
    src/editor/editor_view.cpp
    src/editor/editor_view.h
    src/editor/find_bar.cpp
    src/editor/find_bar.h
    src/editor/find_engine.cpp
    src/editor/find_engine.h
    src/editor/lexers.h
    src/editor/lexer_adapter.cpp
    src/editor/minimap_view.cpp
    src/editor/minimap_view.h
    src/editor/scanner.h
    src/editor/scanner_c.cpp
    src/editor/scanner_cmake.cpp
    src/editor/scanner_json.cpp
    src/editor/scanner_just.cpp
    src/editor/scanner_markdown.cpp
    src/editor/scanner_python.cpp
    src/editor/scanner_sh.cpp
    src/editor/scanner_toml.cpp
    src/editor/dialect.cpp
    src/editor/scanner_turmeric.cpp
    src/editor/theme_loader.cpp
    src/editor/theme_loader.h
    src/platform/shortcuts.cpp
    src/platform/shortcuts.h
    src/lsp/lsp_client.cpp
    src/lsp/lsp_client.h
    src/lsp/lsp_location.h
    src/lsp/lsp_symbol.h
    src/lsp/lsp_manager.cpp
    src/lsp/lsp_manager.h
    src/lsp/lsp_position.cpp
    src/lsp/lsp_position.h
    src/lsp/lsp_transport.cpp
    src/lsp/lsp_transport.h
    src/repl/project_runner.cpp
    src/repl/project_runner.h
    src/trace/trace_runner.cpp
    src/trace/trace_runner.h
    src/repl/pty_session.h
    src/repl/terminal_view.cpp
    src/repl/terminal_view.h
    src/repl/repl_session.cpp
    src/repl/repl_session.h
    src/repl/tur_invocation.cpp
    src/repl/tur_invocation.h
    src/repl/experiment_flags.cpp
    src/repl/experiment_flags.h
    src/repl/run_buffer.cpp
    src/repl/run_buffer.h
    src/control/control_server.cpp
    src/control/control_server.h
    src/control/control_connection.cpp
    src/control/control_connection.h
    src/control/control_handlers.cpp
    src/control/control_handlers.h
    src/debug/dap_client.cpp
    src/debug/dap_client.h
    src/debug/breakpoint_model.cpp
    src/debug/breakpoint_model.h
    src/debug/debug_session.cpp
    src/debug/debug_session.h
    src/debug/timeline_strip.cpp
    src/debug/timeline_strip.h
    src/debug/debugger_view.cpp
    src/debug/debugger_view.h
    src/plugin/plugin_host.cpp
    src/plugin/plugin_host.h
    src/plugin/plugin_natives.cpp
    src/plugin/plugin_natives.h
    src/plugin/hook_bus.cpp
    src/plugin/hook_bus.h
    src/plugin/snippet_session.cpp
    src/plugin/snippet_session.h
    src/plugin/command_registry.cpp
    src/plugin/command_registry.h
    src/plugin/command_palette.cpp
    src/plugin/command_palette.h
    src/plugin/syntax_descriptor.cpp
    src/plugin/syntax_descriptor.h
    src/plugin/scanner_plugin_syntax.cpp
    src/plugin/scanner_plugin_syntax.h
    ${TROWEL_RESOURCES}
)
target_include_directories(trowel_lib PUBLIC src)
target_include_directories(trowel_lib PRIVATE "${CMAKE_BINARY_DIR}/generated")
# The pty backend is per-platform: forkpty on POSIX, ConPTY on Windows.
# Two files rather than one with #ifdefs -- they share only the interface,
# and the Windows one needs windows.h at the top of the translation unit.
if(WIN32)
    target_sources(trowel_lib PRIVATE src/repl/pty_session_win.cpp)
else()
    target_sources(trowel_lib PRIVATE src/repl/pty_session.cpp)
endif()

target_link_libraries(trowel_lib PUBLIC Qt6::Widgets Qt6::Network Qt6::Concurrent scintilla_qt)
target_compile_options(trowel_lib PRIVATE
    -Wall -Wextra -Wpedantic -Werror
)

set(TROWEL_APP_ICON "${CMAKE_SOURCE_DIR}/resources/trowel.icns")
set_source_files_properties("${TROWEL_APP_ICON}" PROPERTIES
    MACOSX_PACKAGE_LOCATION "Resources"
)

qt_add_executable(trowel
    src/main.cpp
    ${TROWEL_APP_ICON}
)
target_link_libraries(trowel PRIVATE trowel_lib)

# Windows: a GUI subsystem binary, not a console one.
#
# Two reasons, and the second is not obvious.  The visible one is that a CUI
# binary pops a console window when launched from Explorer, behind the editor.
#
# The load-bearing one is the pseudo-console.  A CUI process launched from a
# shell is handed INHERITABLE std handles, and a child created with
# PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE picks those up in preference to the
# pty -- so the REPL child would write to whatever launched Trowel instead of
# to the terminal view, and the pty would carry only ConPTY's own init
# sequences.  Measured: 16 bytes through the pty with inheritable handles
# present, 134 bytes (program output plus cursor/clear/title escapes) with
# them cleared.  A GUI process has NULL std handles and is in the second
# situation by construction.  See src/repl/pty_session_win.cpp.
if(WIN32)
    set_target_properties(trowel PROPERTIES WIN32_EXECUTABLE TRUE)
endif()

# ---- Bundle a prebuilt Turmeric toolchain next to the editor ----------------
# Trowel ships a pinned `tur` so a fresh install has a working REPL / run-file
# without the user installing Turmeric separately. The archive is staged
# verbatim, so its internal layout is whatever the pinned version published;
# bundledTurPath() (src/repl/repl_session.cpp) probes for either shape under:
#   macOS: Trowel.app/Contents/Resources/turmeric/
#   Linux: <dir-of-trowel-binary>/turmeric/
# `tur` locates its stdlib by walking up from its own directory, so no env var
# is needed. When no prebuilt matches the host, we skip bundling and fall back
# to `tur` on PATH at runtime.
# Intentionally a normal (non-cache) variable so bumping it here is the single
# source of truth: the per-arch SHA-256s below are pinned to this exact tag, so
# the version must not be independently overridable via -D (which would leave a
# stale cached value pointing at mismatched hashes).
set(TROWEL_TURMERIC_VERSION "v0.73.0")
# The docs pack is platform-independent, so one hash covers every host. It is
# pinned to the same tag as the toolchain: the in-app docs must describe the
# `tur` the user is running, not whatever the website serves today. Bump both
# together; the hash is the docs line of the release's sha256sums.txt.
set(TROWEL_TURMERIC_DOCS_SHA "191af648e96785326d069b6077ed6bc61bcc1f87edbe58c184e9a0bbbfacb5bd")

# Select the release asset + its SHA-256 for this platform/arch. Hashes are from
# the release's sha256sums.txt.
#
# `_turmeric_ext` exists because the Windows asset is a .zip where the others
# are .tar.gz. The archive LAYOUT no longer needs a per-platform branch here:
# Windows has always shipped the PREFIX layout (bin/ include/ lib/ share/) and
# the .tar.gz targets were flat through v0.46.0 before being unified onto it.
# The pin is past the unification now, so every target ships the prefix layout
# and that is the branch bundledTurPath() (src/repl/repl_session.cpp) takes --
# but it still accepts either, which is what lets this pin move backwards as
# well as forwards. See the turmeric-side report `unify-release-archive-layout`.
set(_turmeric_key "")
set(_turmeric_ext "tar.gz")
if(APPLE)
    if(CMAKE_HOST_SYSTEM_PROCESSOR STREQUAL "arm64" OR
       CMAKE_OSX_ARCHITECTURES MATCHES "arm64")
        set(_turmeric_key "macos-arm64")
        set(_turmeric_sha "39154537018400a31f47d1fb7abdb85fc3f00c5c0feafd010911f853521420e6")
    endif()
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|amd64)$")
        set(_turmeric_key "linux-x86_64")
        set(_turmeric_sha "a77dc1ebd31f1d15734fa79cb379a9376c95d21bbcc05a4c29e0a4874bf907ea")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$")
        set(_turmeric_key "linux-aarch64")
        set(_turmeric_sha "c80649cc760e2d87988ac031764d0488ced2e0a453846a2afd0dc0cf9a0bf0fd")
    endif()
elseif(WIN32)
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "^([Aa][Mm][Dd]64|x86_64|X86)$" OR
       CMAKE_SIZEOF_VOID_P EQUAL 8)
        set(_turmeric_key "windows-x86_64")
        set(_turmeric_ext "zip")
        set(_turmeric_sha "e6ace11f70502fe2edb9d594e9114119351dcd9f4d30732e015b7cfff1999d45")
    endif()
endif()

# Regenerated whenever the version above changes, which is what forces the
# `trowel` target to relink and therefore reruns the POST_BUILD staging below.
# See the comment in cmake/build_info.h.in — without this, bumping the toolchain
# leaves the previous `tur` staged in the bundle and the build says it has
# nothing to do.
if(_turmeric_key)
    set(TROWEL_BUNDLED_TURMERIC "${TROWEL_TURMERIC_VERSION}")
else()
    set(TROWEL_BUNDLED_TURMERIC "")
endif()
configure_file(
    "${CMAKE_SOURCE_DIR}/cmake/build_info.h.in"
    "${CMAKE_BINARY_DIR}/generated/trowel/build_info.h"
    @ONLY
)
target_include_directories(trowel PRIVATE "${CMAKE_BINARY_DIR}/generated")

if(_turmeric_key)
    include(FetchContent)
    FetchContent_Declare(turmeric_prebuilt
        URL      "https://github.com/turmeric-lang/turmeric/releases/download/${TROWEL_TURMERIC_VERSION}/turmeric-${TROWEL_TURMERIC_VERSION}-${_turmeric_key}.${_turmeric_ext}"
        URL_HASH SHA256=${_turmeric_sha}
    )
    FetchContent_MakeAvailable(turmeric_prebuilt)

    # Stage next to the built binary. On macOS this lands inside the app bundle
    # BEFORE codesigning (POST_BUILD commands run in the order added, and the
    # codesign command below is added later), so the signature seals it in.
    if(APPLE)
        set(_turmeric_stage_dir "$<TARGET_BUNDLE_CONTENT_DIR:trowel>/Resources/turmeric")
    else()
        set(_turmeric_stage_dir "$<TARGET_FILE_DIR:trowel>/turmeric")
    endif()

    # REMOVE the stage directory before copying into it. `copy_directory` merges
    # rather than replaces, so without this every file a PREVIOUS pin staged
    # survives the bump. That is not theoretical: bumping v0.46.0 -> v0.60.1 on a
    # tree that had once been pinned to v0.42.2 left a v0.42.2 `tur` and its
    # stdlib at the archive root (the flat layout) beside the v0.60.1 one under
    # `bin/` (the prefix layout), in the same bundle, both codesigned in.
    # bundledTurPath() probes `bin/` first so the right one still ran, which is
    # exactly why this went unnoticed -- the wrong binary was reachable, merely
    # not reached.
    add_custom_command(TARGET trowel POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E rm -rf "${_turmeric_stage_dir}"
        COMMAND ${CMAKE_COMMAND} -E copy_directory
            "${turmeric_prebuilt_SOURCE_DIR}" "${_turmeric_stage_dir}"
        COMMENT "Staging Turmeric ${TROWEL_TURMERIC_VERSION} (${_turmeric_key}) next to trowel"
        VERBATIM
    )
else()
    message(WARNING
        "No prebuilt Turmeric for ${CMAKE_SYSTEM_NAME}/${CMAKE_SYSTEM_PROCESSOR}; "
        "Trowel will fall back to `tur` on PATH at runtime.")
endif()

# ---- Bundle the Turmeric docs pack for the in-app docs tab -----------------
# `turmeric-docs-<tag>.tar.gz` is ~2.9 MB (6.5 MB unpacked) against a ~6 MB
# toolchain archive, so bundling it is cheap and keeps Help > Turmeric
# Documentation working offline. Only what DocsPack reads is staged -- the
# index plus the guide and API article bodies; the pack's own css/js and its
# spices page are for the browser renderers.
include(FetchContent)
FetchContent_Declare(turmeric_docs_pack
    URL      "https://github.com/turmeric-lang/turmeric/releases/download/${TROWEL_TURMERIC_VERSION}/turmeric-docs-${TROWEL_TURMERIC_VERSION}.tar.gz"
    URL_HASH SHA256=${TROWEL_TURMERIC_DOCS_SHA}
)
FetchContent_MakeAvailable(turmeric_docs_pack)
set(_docs_pack_src "${turmeric_docs_pack_SOURCE_DIR}/web/public/docs-pack")
if(NOT EXISTS "${_docs_pack_src}/index.json")
    message(FATAL_ERROR "Docs pack ${TROWEL_TURMERIC_VERSION} has no web/public/docs-pack/index.json "
                        "(looked in ${turmeric_docs_pack_SOURCE_DIR}); its layout changed.")
endif()
if(APPLE)
    set(_docs_stage_dir "$<TARGET_BUNDLE_CONTENT_DIR:trowel>/Resources/turmeric-docs")
else()
    set(_docs_stage_dir "$<TARGET_FILE_DIR:trowel>/turmeric-docs")
endif()
# rm -rf first for the same reason as the toolchain: copy_directory merges.
add_custom_command(TARGET trowel POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E rm -rf "${_docs_stage_dir}"
    COMMAND ${CMAKE_COMMAND} -E make_directory "${_docs_stage_dir}"
    COMMAND ${CMAKE_COMMAND} -E copy "${_docs_pack_src}/index.json" "${_docs_stage_dir}/index.json"
    COMMAND ${CMAKE_COMMAND} -E copy_directory "${_docs_pack_src}/guides" "${_docs_stage_dir}/guides"
    COMMAND ${CMAKE_COMMAND} -E copy_directory "${_docs_pack_src}/api" "${_docs_stage_dir}/api"
    COMMENT "Staging Turmeric ${TROWEL_TURMERIC_VERSION} docs pack next to trowel"
    VERBATIM
)


# ---- Link libturi (in-process Turmeric eval) into trowel_lib ---------------
# The prebuilt archive fetched above ships lib/libturi.a and the C embedding
# headers under include/turi/.  Linking it lets the PluginHost evaluate Turmeric
# source in-process without spawning a child.  The archive layout is the prefix
# one (lib/ include/ at the archive root) for every pinned version past v0.46.0.
if(_turmeric_key)
    target_link_libraries(trowel_lib PRIVATE
        ${turmeric_prebuilt_SOURCE_DIR}/lib/libturi.a
        ${turmeric_prebuilt_SOURCE_DIR}/lib/libturt_runtime.a
        ${turmeric_prebuilt_SOURCE_DIR}/lib/libturt_preamble.a
    )
    # libtur_mir.a is the MIR JIT that libturi's interpreter calls C through:
    # without it (and the provider PluginHost installs at startup) every
    # `extern-c` in a plugin -- the whole `ffi` capability -- quietly returns
    # nil. Every archive since v0.60.1 ships it (x86-64 and arm64 hosts); it
    # must come after libturi.a, whose JIT objects reference it. The FFI
    # thunks it compiles need no system headers, so a plugin's FFI works on a
    # machine with no C toolchain. On macOS the JIT needs the allow-jit
    # entitlement (resources/trowel.entitlements).
    set(_tur_mir "${turmeric_prebuilt_SOURCE_DIR}/lib/libtur_mir.a")
    if(EXISTS "${_tur_mir}")
        target_link_libraries(trowel_lib PRIVATE "${_tur_mir}")
        target_compile_definitions(trowel_lib PRIVATE TROWEL_TURI_JIT=1)
    else()
        message(WARNING "Turmeric archive has no lib/libtur_mir.a: plugin FFI "
                        "(extern-c) will be unavailable")
    endif()
    # SYSTEM: turi/value.h is a C header whose inline constructors use C99
    # compound literals and mixed designated initializers. Under C++ with
    # -Wpedantic -Werror, GCC rejects those ("ISO C++ forbids compound-literals",
    # "either all initializer clauses should be designated or none") -- which
    # turned the Linux and Windows (MinGW) CI builds red the day libturi was
    # linked in. The clang-only pragmas in src/plugin/turi_api.h never covered
    # GCC. A system include dir silences warnings from a header we do not own
    # on every compiler, and keeps -Werror for Trowel's own code.
    #
    # That covers the compound literals but not the second diagnostic: in C++20
    # mode GCC makes a brace list that designates SOME clauses a hard error
    # (`(TuriValue){TURI_INT, .as_int = i}`), and no flag or pragma reaches it.
    # So stage a copy of value.h with the leading tag designated too -- the form
    # turi_nil() already uses -- in an include dir searched BEFORE the archive's.
    # The rewrite is a no-op on a header that is already uniform, so it retires
    # itself once upstream fixes the header; see
    # docs/reported/turi-value-h-not-cxx-under-gcc.md.
    set(_turi_compat_dir "${CMAKE_BINARY_DIR}/turi-compat/include")
    file(READ "${turmeric_prebuilt_SOURCE_DIR}/include/turi/value.h" _turi_value_h)
    string(REGEX REPLACE "\\(TuriValue\\)\\{(TURI_[A-Z_]+)," "(TuriValue){.tag = \\1,"
           _turi_value_h "${_turi_value_h}")
    file(CONFIGURE OUTPUT "${_turi_compat_dir}/turi/value.h"
         CONTENT "${_turi_value_h}" @ONLY)
    target_include_directories(trowel_lib SYSTEM PRIVATE
        "${_turi_compat_dir}"
        ${turmeric_prebuilt_SOURCE_DIR}/include
    )
    # libturi needs pthread and dl (statically linked, so repeat them here).
    find_library(PTHREAD_LIBRARY pthread)
    if(PTHREAD_LIBRARY)
        target_link_libraries(trowel_lib PRIVATE ${PTHREAD_LIBRARY})
    endif()
    find_library(DL_LIBRARY dl)
    if(DL_LIBRARY)
        target_link_libraries(trowel_lib PRIVATE ${DL_LIBRARY})
    endif()
    # On Windows libturi uses Winsock (io_iocp.c, reactor.c) and shlwapi
    # (fs/glob's PathMatchSpecA). Turmeric's own libturi target carries them as
    # INTERFACE libraries; linking the archive by path drops that, so name them.
    if(WIN32)
        target_link_libraries(trowel_lib PRIVATE ws2_32 shlwapi)
    endif()
endif()

if(APPLE)
    set_target_properties(trowel PROPERTIES
        MACOSX_BUNDLE TRUE
        MACOSX_BUNDLE_BUNDLE_NAME "Trowel"
        MACOSX_BUNDLE_GUI_IDENTIFIER "com.turmeric-lang.TrowelEditor"
        MACOSX_BUNDLE_BUNDLE_VERSION "${PROJECT_VERSION}"
        MACOSX_BUNDLE_SHORT_VERSION_STRING "${PROJECT_VERSION}"
        MACOSX_BUNDLE_ICON_FILE "trowel.icns"
        MACOSX_BUNDLE_INFO_PLIST "${CMAKE_SOURCE_DIR}/resources/Info.plist.in"
    )

    # Ship the `trowel` CLI shim inside the bundle so Homebrew's cask can
    # symlink it onto PATH. This must run BEFORE codesigning below — the
    # bundle signature seals Contents/Resources, so staging afterwards would
    # invalidate the signature. POST_BUILD commands run in the order added.
    add_custom_command(TARGET trowel POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy
            "${CMAKE_SOURCE_DIR}/resources/trowel-cli.sh"
            "$<TARGET_BUNDLE_CONTENT_DIR:trowel>/Resources/trowel"
        COMMAND chmod +x "$<TARGET_BUNDLE_CONTENT_DIR:trowel>/Resources/trowel"
        COMMENT "Staging trowel CLI shim into app bundle"
        VERBATIM
    )

    set(TROWEL_CODESIGN_IDENTITY "" CACHE STRING
        "Developer ID Application identity (SHA1 or name) used to codesign Trowel.app. Empty disables signing.")
    set(TROWEL_CODESIGN_ENTITLEMENTS
        "${CMAKE_SOURCE_DIR}/resources/trowel.entitlements"
        CACHE FILEPATH
        "Path to the entitlements plist used when codesigning Trowel.app.")
    set(TROWEL_CODESIGN_TOOLCHAIN_ENTITLEMENTS
        "${CMAKE_SOURCE_DIR}/resources/turmeric.entitlements"
        CACHE FILEPATH
        "Path to the entitlements plist used when codesigning the bundled Turmeric toolchain.")

    if(NOT TROWEL_CODESIGN_IDENTITY STREQUAL "")
        # Bundle the Qt frameworks (and platform/style plugins) INTO the app so
        # it is self-contained. Without this the notarized binary keeps its
        # build-machine LC_LOAD_DYLIB paths into Homebrew's /opt/homebrew Qt,
        # which a Finder launch either can't find or — because Homebrew's Qt is
        # ad-hoc signed with a different Team ID — is refused from loading under
        # the hardened runtime, aborting before main(). macdeployqt copies the
        # frameworks under Contents/Frameworks + Contents/PlugIns and rewrites
        # the install names to @rpath. It runs BEFORE codesign below (POST_BUILD
        # commands run in the order added) so codesign-app.sh re-signs the
        # freshly bundled frameworks and plugins with our Developer ID.
        #
        # Locate macdeployqt next to qmake rather than trusting PATH, so a build
        # that found Qt via CMAKE_PREFIX_PATH uses that same Qt's tool.
        get_target_property(_trowel_qmake_loc Qt6::qmake IMPORTED_LOCATION)
        get_filename_component(_trowel_qt_bin_dir "${_trowel_qmake_loc}" DIRECTORY)
        find_program(MACDEPLOYQT_EXECUTABLE
            NAMES macdeployqt
            HINTS "${_trowel_qt_bin_dir}"
            REQUIRED)

        add_custom_command(TARGET trowel POST_BUILD
            COMMAND "${MACDEPLOYQT_EXECUTABLE}"
                "$<TARGET_BUNDLE_DIR:trowel>"
                -no-strip
            COMMENT "Bundling Qt frameworks into Trowel.app with macdeployqt"
            VERBATIM
        )

        add_custom_command(TARGET trowel POST_BUILD
            COMMAND "${CMAKE_SOURCE_DIR}/scripts/codesign-app.sh"
                "${TROWEL_CODESIGN_IDENTITY}"
                "${TROWEL_CODESIGN_ENTITLEMENTS}"
                "$<TARGET_BUNDLE_DIR:trowel>"
                "${TROWEL_CODESIGN_TOOLCHAIN_ENTITLEMENTS}"
            COMMENT "Codesigning Trowel.app with ${TROWEL_CODESIGN_IDENTITY}"
            VERBATIM
        )
    endif()
endif()

# ---- Linux install layout ---------------------------------------------------
# Install the binary with the bundled Turmeric toolchain as a sibling `turmeric/`
# directory, matching the runtime probe in src/repl/repl_session.cpp. That probe
# accepts EITHER published archive layout -- `turmeric/bin/tur` for the prefix
# layout the releases have used since Turmeric v0.47.0, and `turmeric/tur` for
# the flat one before it -- and the staged tree is whichever shape the pin
# fetched, so neither path can be assumed here.
#
# This comment used to name the flat path alone, which is the assumption that
# broke every AppImage build from v0.3.0 to v0.3.1: scripts/build-appimage.sh
# hardcoded it for its `ldd` lookup. Keep both spellings in mind when touching
# anything that reaches into the staged toolchain.
#
# This is what the AppImage recipe (docs/guides) stages into the AppDir.
# Desktop-file, icon, and MIME integration are added in a later step.
if(NOT APPLE)
    include(GNUInstallDirs)
    install(TARGETS trowel RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
    if(_turmeric_key)
        install(DIRECTORY "${turmeric_prebuilt_SOURCE_DIR}/"
                DESTINATION "${CMAKE_INSTALL_BINDIR}/turmeric"
                USE_SOURCE_PERMISSIONS)
    endif()

    # Desktop integration: .desktop launcher, XDG MIME type for .tur/.sweet, and
    # the hicolor icon set. These land in the standard XDG data locations; the
    # AppImage recipe (scripts/build-appimage.sh) installs into an AppDir and
    # linuxdeploy picks them up from here.
    install(FILES "${CMAKE_SOURCE_DIR}/resources/linux/trowel.desktop"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/applications")
    install(FILES "${CMAKE_SOURCE_DIR}/resources/linux/trowel.xml"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/mime/packages")
    install(FILES "${CMAKE_SOURCE_DIR}/resources/linux/com.turmeric_lang.Trowel.metainfo.xml"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/metainfo")
    foreach(_sz 32 48 64 128 256 512)
        install(FILES
            "${CMAKE_SOURCE_DIR}/resources/linux/icons/hicolor/${_sz}x${_sz}/apps/trowel.png"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/icons/hicolor/${_sz}x${_sz}/apps")
    endforeach()
endif()
