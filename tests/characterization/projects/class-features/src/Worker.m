classdef (Abstract) Worker < handle
    % WORKER Method attributes.
    methods
        function obj = Worker(name, varargin)
            % WORKER Make a worker.
        end
        function run(obj, task)
            % RUN A public method.
        end
    end
    methods (Static)
        function w = make(kind)
            % MAKE A static method.
        end
    end
    methods (Abstract)
        % PLAN An abstract method, help above.
        p = plan(obj, goal)
        rest(obj) % REST An abstract method, help after.
    end
    methods (Access = protected)
        function step(obj)
            % STEP A protected method.
        end
    end
    methods (Access = private)
        function tidy(obj)
            % TIDY A private method.
        end
    end
    methods (Hidden)
        function poke(obj)
            % POKE A hidden method.
        end
    end
    methods (Sealed)
        function stop(obj)
            % STOP A sealed method.
        end
    end
    methods (Static, Access = protected)
        function c = count()
            % COUNT A protected static method.
        end
    end
end
