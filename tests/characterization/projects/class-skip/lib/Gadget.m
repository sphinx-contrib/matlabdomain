classdef Gadget < handle
    % GADGET A class for member selection.
    properties
        Count % COUNT A public property.
        Bare
    end
    properties (Access = private)
        Secret % SECRET A private property.
    end
    methods
        function obj = Gadget()
            % GADGET The constructor.
        end
        function alpha(obj)
            % ALPHA A public method.
        end
        function second(obj)
            % SECOND A public method the hook skips.
        end
    end
    methods (Access = private)
        function hush(obj)
            % HUSH A private method.
        end
        function mute(obj)
            % MUTE Another private method.
        end
    end
end
