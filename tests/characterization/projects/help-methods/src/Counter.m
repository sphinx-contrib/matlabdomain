classdef Counter
    % COUNTER A class whose methods have help in several places.
    methods
        function obj = after(obj)
            % AFTER Help after the function line.
        end
        % BEFORE Block before the function line, ignored.
        function obj = before(obj)
        end
        % BOTH Block before the function line, ignored.
        function obj = both(obj)
            % BOTH Help after the function line.
        end
    end
end

% LOCAL Block before a local function of the class file.
function local_of_class
% LOCAL_OF_CLASS Help of the local function.
end
