classdef Signal < handle
    % SIGNAL Events with attributes.
    events
        Changed % CHANGED A public event.
    end
    events (ListenAccess = protected)
        Heard % HEARD Only subclasses listen.
    end
    events (NotifyAccess = private)
        % SENT Only the class notifies, help above.
        Sent
    end
    events (Hidden)
        Muted % MUTED A hidden event.
    end
    events (ListenAccess = private)
        Quiet % QUIET A private event.
    end
end
