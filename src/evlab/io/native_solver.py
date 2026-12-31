"""Keep pyFEMM, its COM server and native faults outside the Qt process."""
import logging
import multiprocessing
import sys


def _solve(operation, args, progress, cancelled):
    if operation == "static":
        from evlab.io import femm_model
        case, out, png, indices = args
        return femm_model.run(case, out, progress=lambda k, n: progress((k, n)),
                              cancelled=cancelled, frames_png=png, solve=indices)
    import pythoncom
    from evlab.io import cage
    directory, rotor, case, frequencies = args
    pythoncom.CoInitialize()
    try:
        cage.sweep(directory, rotor, case.gap_layers, case=case,
                   frequencies=frequencies, capture=True, progress=progress)
        return directory
    finally:
        pythoncom.CoUninitialize()


def _child(operation, args, sender, stop):
    from evlab import diagnostics
    diagnostics.start()
    try:
        result = _solve(operation, args, lambda value: sender.send(("step", value)), stop.is_set)
        sender.send(("done", result))
    except Exception as exc:
        logging.getLogger(__name__).exception("Calcul FEMM")
        sender.send(("error", str(exc)))
    finally:
        sender.close()


def run(operation, args, progress, cancelled=lambda: False):
    if sys.platform != "win32":
        return _solve(operation, args, progress, cancelled)
    ctx = multiprocessing.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    stop = ctx.Event()
    child = ctx.Process(target=_child, args=(operation, args, sender, stop))
    child.start()
    sender.close()
    log = logging.getLogger(__name__)
    log.info("FEMM %s, processus %s", operation, child.pid)
    try:
        while True:
            if cancelled():
                stop.set()
            if receiver.poll(0.15):
                status, data = receiver.recv()
                if status == "step":
                    progress(data)
                elif status == "done":
                    return data
                else:
                    raise ValueError(f"Calcul FEMM interrompu · {data}")
            elif not child.is_alive():
                raise EOFError
    except (EOFError, OSError) as exc:
        child.join(timeout=2)
        log.exception("Arrêt du processus FEMM %s", child.exitcode)
        raise ValueError(f"FEMM s’est fermé (code {child.exitcode}). Consultez evlab-{child.pid}.log "
                         "ou ouvrez les mesures enregistrées dans Entrefer FEM.") from exc
    finally:
        receiver.close()
        child.join(timeout=5)
        if child.is_alive():
            child.terminate()
            child.join()
        child.close()
