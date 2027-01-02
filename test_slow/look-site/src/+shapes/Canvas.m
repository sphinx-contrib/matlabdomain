classdef (Sealed) Canvas < handle
    % CANVAS A drawing area that holds shapes.
    %
    %   c = shapes.Canvas(w, h) creates an empty canvas of W by H pixels.
    %
    %   The class has a member of each object type and each access, so that the
    %   options of mat:autoclass have something to choose from.
    %
    %   Canvas Properties:
    %     Width - Width, in pixels
    %     Height - Height, in pixels
    %
    %   Canvas Methods:
    %     add - Draw a shape on the canvas
    %
    %   See also shapes.Shape, shapes.Circle

    properties
        Width (1,1) double {mustBePositive} = 100  % Width, in pixels
        Height (1,1) double {mustBePositive} = 80  % Height, in pixels
        % PALETTE Named colors. The default is written over three lines.
        Palette cell = {'red', [1 0 0]; ...
                        'green', [0 1 0]; ...
                        'blue', [0 0 1]}  % Not the help: it is on the last line
        NoHelp = 0
    end

    properties (Constant)
        MaxShapes = 64  % The most shapes a canvas holds
    end

    properties (Dependent)
        Area  % Width times height
    end

    properties (SetAccess = private)
        Shapes = {}  % The shapes drawn so far
    end

    properties (Access = protected)
        Dirty (1,1) logical = false  % True after a change, until the next redraw
    end

    properties (Access = private)
        Cache  % Rendered pixels
    end

    properties (Hidden)
        DebugLevel = 0  % Hidden from the listing by default
    end

    properties (Access = {?shapes.Shape})
        Owner  % Set by a shape that joins the canvas
    end

    events
        ShapeAdded  % After a shape is added
        Cleared  % After every shape is removed
    end

    events (ListenAccess = protected)
        Redrawn  % After the canvas is painted again
    end

    methods
        function obj = Canvas(w, h)
            % CANVAS Create an empty canvas.
            %
            %   Inputs:
            %     w - Width, in pixels
            %     h - Height, in pixels
            obj.Width = w;
            obj.Height = h;
        end

        function a = get.Area(obj)
            a = obj.Width * obj.Height;
        end

        function add(obj, shape)
            % ADD Draw a shape on the canvas.
            obj.Shapes{end + 1} = shape;
            obj.Dirty = true;
            notify(obj, "ShapeAdded");
        end

        function clear(obj)
            % CLEAR Remove every shape.
            obj.Shapes = {};
            notify(obj, "Cleared");
        end

        function n = count(obj)
            n = numel(obj.Shapes);
        end
    end

    methods (Static)
        function c = square(side)
            % SQUARE A canvas with equal sides.
            c = shapes.Canvas(side, side);
        end
    end

    methods (Access = 'protected')
        function redraw(obj)
            % REDRAW Paint the shapes again.
            obj.Dirty = false;
        end
    end

    methods (Access = private)
        function resetCache(obj)
            % RESETCACHE Forget the rendered pixels.
            obj.Cache = [];
        end
    end

    methods (Hidden)
        function dump(obj)
            % DUMP Print the internal state.
            disp(obj.Cache);
        end
    end

    methods (Access = {?shapes.Shape})
        function attach(obj, shape)
            % ATTACH Called by a shape that joins the canvas.
            obj.Owner = shape;
        end
    end
end
